# Repeated measurements
The following JSON is a synthetic example of the schema, not measured performance. Use the same release app, device, method and workload before/after. Lower-is-better metrics only; at least five finite nonnegative samples per metric. Record build identity, thermal/network conditions and instrument calibration separately.

```json
{"device":"example-device","workload":"example-workload","method":"adb-PSS","package":"org.example.app","variant":"release","samples":{"pss_kib":[100,101,102,99,100]}}
```
