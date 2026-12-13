/* minidns: answers every A query with 10.99.0.99 (AAAA/other: empty NOERROR). For testing systemd-resolved forwarding. */
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>
int main(int argc, char **argv) {
    int s = socket(AF_INET, SOCK_DGRAM, 0); struct sockaddr_in a = { .sin_family = AF_INET, .sin_port = htons(53) };
    a.sin_addr.s_addr = argc > 1 ? inet_addr(argv[1]) : INADDR_ANY;
    if (bind(s, (struct sockaddr *)&a, sizeof a) < 0) { perror("bind"); return 1; }
    setvbuf(stdout, NULL, _IOLBF, 0); printf("minidns listening\n");
    unsigned char b[512];
    for (;;) {
        struct sockaddr_in c; socklen_t cl = sizeof c; ssize_t n = recvfrom(s, b, sizeof b, 0, (struct sockaddr *)&c, &cl);
        if (n < 12) continue;
        int i = 12; while (i < n && b[i]) i += b[i] + 1; i++;  /* end of QNAME */
        if (i + 4 > n) continue;
        int qtype = (b[i] << 8) | b[i + 1]; int qend = i + 4;
        char name[128] = ""; for (int j = 12; j < i - 1 && b[j];) { int l = b[j++]; strncat(name, (char *)b + j, l); strcat(name, "."); j += l; }
        b[2] = 0x81; b[3] = 0x80; b[6] = 0; b[7] = qtype == 1; b[8] = b[9] = b[10] = b[11] = 0; int len = qend;
        if (qtype == 1) { unsigned char r[] = { 0xc0, 0x0c, 0, 1, 0, 1, 0, 0, 0, 60, 0, 4, 10, 99, 0, 99 }; memcpy(b + len, r, sizeof r); len += sizeof r; }
        printf("query %s type=%d\n", name, qtype); sendto(s, b, len, 0, (struct sockaddr *)&c, cl);
    }
}
