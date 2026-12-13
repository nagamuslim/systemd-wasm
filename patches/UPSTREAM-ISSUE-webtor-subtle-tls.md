# subtle-tls: `AsyncWrite::poll_write` emits oversized TLS records and re-sends data on `Pending` (large uploads kill the Tor channel)

Repo: privacy-ethereum/webtor-rs, crate `subtle-tls`, file `src/stream.rs`, `impl AsyncWrite for TlsStream` (TLS 1.3).

## Symptoms
A Tor stream (`TorClient::connect`) that uploads more than roughly 130-150 KB (or a single write larger than ~16 KB) fails with
`Stream protocol violation: stream channel disappeared without END cell?`. Downloads are fine. The first relay hop logs at debug level:
`TLS error while reading with <addr>: packet length too long (in SSL routines)` and then resets the connection.

## Root cause (two bugs in `poll_write`)
1. The whole input buffer is passed to `encrypt_record_sync`, producing ONE record regardless of size. RFC 8446 section 5.1 limits a record to 2^14 plaintext
   bytes, so any write above 16384 bytes yields a record the peer rejects ("packet length too long"). Above ~64 KB the 16-bit length field also wraps.
   (`record.rs` has a chunking loop in the async `write_app_data` path, but `poll_write` uses the sync encrypt path without it.)
2. When the inner writer returns `Poll::Pending` after the record has been encrypted, the code stores the ciphertext in `record_write_buffer` and returns `Poll::Pending`.
   The caller retries `poll_write` with the SAME bytes, which are encrypted again (AEAD sequence number advanced twice) and sent after the buffered record: duplicated data.

## Fix (patches/7-tls-record-fragmentation.patch, ~10 lines)
* Cap each call to `MAX_PLAINTEXT_SIZE` (16384) and return the accepted length (partial writes are valid `AsyncWrite` behaviour).
* In the `Pending` branch keep the encrypted record in `record_write_buffer` and return `Poll::Ready(Ok(buf.len()))`; the next `poll_write`/`poll_flush` drains it first.

## Verification
Local private Tor network + Snowflake-WebSocket shim, uploads through `TorClient::connect` to an HTTP POST sink, SHA-256 compared:
150 KB, 300 KB, 1 MB, 5 MB all byte-exact after the patch; all failed before. Downloads, pip, git clone, TLS-over-Tor unchanged.
Not tested against the real Snowflake network.

## Separate, optional observation (patches/6-smux-send-window.patch, NOT needed for the fix above)
`SmuxStream::poll_write` contains `if !self.state.can_send(buf.len()) { // For now, just try anyway - proper impl would wait }`, i.e. the peer's smux v2 window is ignored.
Patch 6 implements the wait (partial write + waker woken on UPD). It was only tested against a local shim; if a real server only sends UPD after consuming much more than the
initial 65535 bytes, a client honoring a 65535 window could stall, so treat it as optional/unverified.
