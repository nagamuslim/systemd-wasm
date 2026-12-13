/* minidot: DNS-over-TLS responder (RFC 7858) for tests. Answers every A query with 10.99.0.99, AAAA/other: empty NOERROR. */
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>
#include <openssl/ssl.h>
#include <openssl/err.h>
static int rd(SSL *s, unsigned char *b, int n) { int g = 0; while (g < n) { int k = SSL_read(s, b + g, n - g); if (k <= 0) return -1; g += k; } return n; }
int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    SSL_CTX *ctx = SSL_CTX_new(TLS_server_method());
    if (!ctx || SSL_CTX_use_certificate_file(ctx, "/etc/ssl/dot-test/cert.pem", SSL_FILETYPE_PEM) != 1 || SSL_CTX_use_PrivateKey_file(ctx, "/etc/ssl/dot-test/key.pem", SSL_FILETYPE_PEM) != 1) { ERR_print_errors_fp(stderr); return 1; }
    int ls = socket(AF_INET, SOCK_STREAM, 0), one = 1; setsockopt(ls, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    struct sockaddr_in a = { .sin_family = AF_INET, .sin_port = htons(853) }; a.sin_addr.s_addr = argc > 1 ? inet_addr(argv[1]) : INADDR_ANY;
    if (bind(ls, (struct sockaddr *)&a, sizeof a) < 0 || listen(ls, 4) < 0) { perror("bind/listen"); return 1; }
    printf("minidot listening (TLS)\n");
    for (;;) {
        int c = accept(ls, NULL, NULL); if (c < 0) continue;
        SSL *s = SSL_new(ctx); SSL_set_fd(s, c);
        if (SSL_accept(s) != 1) { printf("handshake failed\n"); ERR_print_errors_fp(stdout); SSL_free(s); close(c); continue; }
        printf("TLS handshake ok (%s)\n", SSL_get_version(s));
        for (;;) {
            unsigned char l[2], b[600]; if (rd(s, l, 2) < 0) break; int n = (l[0] << 8) | l[1]; if (n < 12 || n > 512 || rd(s, b, n) < 0) break;
            int i = 12; while (i < n && b[i]) i += b[i] + 1; i++; if (i + 4 > n) break;
            int qtype = (b[i] << 8) | b[i + 1], qend = i + 4;
            char name[128] = ""; for (int j = 12; j < i - 1 && b[j];) { int ll = b[j++]; strncat(name, (char *)b + j, ll); strcat(name, "."); j += ll; }
            b[2] = 0x81; b[3] = 0x80; b[6] = 0; b[7] = qtype == 1; b[8] = b[9] = b[10] = b[11] = 0; int len = qend;
            if (qtype == 1) { unsigned char r[] = { 0xc0, 0x0c, 0, 1, 0, 1, 0, 0, 0, 60, 0, 4, 10, 99, 0, 99 }; memcpy(b + len, r, sizeof r); len += sizeof r; }
            printf("DoT query %s type=%d\n", name, qtype);
            unsigned char out[610]; out[0] = len >> 8; out[1] = len & 255; memcpy(out + 2, b, len); SSL_write(s, out, len + 2);
        }
        SSL_shutdown(s); SSL_free(s); close(c);
    }
}
