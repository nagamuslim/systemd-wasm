U="https://loop.test/sysext"; A="--allow-untrusted --repositories-file /dev/null -X https://loop.test/apk/wasm32/Packages.adb"
show("mount: tmpfs-backed upper layer", run("mount | grep -E ' /usr | /var/lib/extensions.mutable ' | cut -c1-170; touch /usr/.w && rm /usr/.w && echo USR_WRITABLE","K1",30))
show("sysext-load demo (url, xz)", run("echo keep > /usr/keepme; sysext-load demo "+U+"/demo.cpio.xz 2>&1 | tail -4; demo; cat /usr/keepme","K2",90))
show("sysext-load zz-ext (update overriding sysext-hello)", run("sysext-load zz-ext "+U+"/zz-ext.cpio >/dev/null 2>&1; sysext-hello; sysext-unload zz-ext >/dev/null 2>&1; sysext-hello","K3",90))
show("sysext-unload demo (keepme must stay)", run("sysext-unload demo 2>&1 | tail -3; demo 2>&1 | head -1; cat /usr/keepme","K4",60))
show("sysext-apk: git as a removable layer", run("sysext-apk 50-git "+A+" git 2>&1 | grep -vE 'pager' | tail -6; git --version; ls /run/extensions","K5",150))
show("unload git layer, keepme stays, then re-add", run("sysext-unload 50-git >/dev/null 2>&1; git --version 2>&1 | head -1; cat /usr/keepme; apk info | tr '\\n' ' '","K6",60))
