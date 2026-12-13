#include <security/pam_appl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <time.h>
static const char *g_pass = "";
#include <string.h>
static int conv(int n, const struct pam_message **m, struct pam_response **r, void *d) {
    (void)d; *r = calloc(n, sizeof **r);
    for (int i = 0; i < n; i++) {
        if (m[i]->msg_style == PAM_PROMPT_ECHO_OFF || m[i]->msg_style == PAM_PROMPT_ECHO_ON) (*r)[i].resp = strdup(g_pass);
        else if (m[i]->msg_style == PAM_TEXT_INFO || m[i]->msg_style == PAM_ERROR_MSG) printf("PAM-MSG: %s\n", m[i]->msg);
    }
    return PAM_SUCCESS;
}
int main(int argc, char **argv) {
    setvbuf(stdout, NULL, _IOLBF, 0);
    pam_handle_t *h = NULL; struct pam_conv c = { conv, NULL };
    const char *svc = argc > 2 ? argv[2] : "wasmtest"; const char *user = argc > 3 ? argv[3] : "root"; g_pass = argc > 4 ? argv[4] : "";
    int rc = pam_start(svc, user, &c, &h); printf("pam_start=%d (%s)\n", rc, pam_strerror(h, rc));
    if (rc) return 1;
    pam_set_item(h, PAM_TTY, "console");
    rc = pam_authenticate(h, 0); printf("authenticate=%d (%s)\n", rc, pam_strerror(h, rc));
    rc = pam_acct_mgmt(h, 0);   printf("acct_mgmt=%d (%s)\n", rc, pam_strerror(h, rc));
    rc = pam_open_session(h, 0); printf("open_session=%d (%s)\n", rc, pam_strerror(h, rc));
    const char *sid = pam_getenv(h, "XDG_SESSION_ID"), *rd = pam_getenv(h, "XDG_RUNTIME_DIR");
    printf("XDG_SESSION_ID=%s XDG_RUNTIME_DIR=%s\n", sid ? sid : "(unset)", rd ? rd : "(unset)"); fflush(stdout);
    { time_t end = time(NULL) + (argc > 1 ? atoi(argv[1]) : 6); while (time(NULL) < end) sleep(1); } /* sleep() is cut short by signals */
    rc = pam_close_session(h, 0); printf("close_session=%d (%s)\n", rc, pam_strerror(h, rc));
    pam_end(h, rc); return 0;
}
