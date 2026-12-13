R="apk add --allow-untrusted --repositories-file /dev/null -X https://loop.test/apk/wasm32/Packages.adb"
show("install into writable /usr, then refresh", run("echo keep > /usr/keepme; "+R+" git 2>&1 | grep -E 'Installing|ERROR' | head -2; git --version; echo '--- refresh'; systemd-sysext refresh 2>&1 | grep -v pager | tail -2; echo -n 'keepme: '; cat /usr/keepme 2>&1 | head -1; echo -n 'git: '; git --version 2>&1 | head -1","P1",90))
show("what survives: /bin (apk curl etc) vs /usr; merged-usr?", run("ls -ld /bin /sbin /lib /usr/bin 2>&1 | cut -c1-70; which curl apk git 2>&1; readlink -f /bin/curl","P2",30))
show("same refresh but with --mutable=ephemeral-import?", run("systemd-sysext refresh --help 2>&1 | grep -iE 'mutable' | head -6 | cut -c1-150","P3",30))
