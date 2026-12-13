U="https://loop.test/sysext"; S="e4cad22104a428d50b340f6856acaf2fc7d095f505a35cfd18258730d18bae21"
show("sysext-load with CORRECT sha256", run("sysext-load demo "+U+"/demo.cpio.xz "+S+" 2>&1 | tail -2; demo","V1",60))
show("sysext-load with WRONG sha256 must refuse", run("sysext-unload demo >/dev/null 2>&1; sysext-load demo2 "+U+"/demo.cpio.xz 0000000000000000000000000000000000000000000000000000000000000000 2>&1 | tail -2; ls /run/extensions","V2",60))
