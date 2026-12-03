"""Ajusta el proyecto Android que genera `tauri android init`:
- permite HTTP sin cifrar (el servidor del PC en la red local es http://),
- firma el release con el keystore de keystore.properties (si existe).
Uso: python scripts/patch-android.py src-tauri/gen/android
"""
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
gradle = root / "app" / "build.gradle.kts"
s = gradle.read_text(encoding="utf-8")

s = s.replace('manifestPlaceholders["usesCleartextTraffic"] = "false"',
              'manifestPlaceholders["usesCleartextTraffic"] = "true"')

if "signingConfigs" not in s:
    if "import java.io.FileInputStream" not in s:
        s = "import java.io.FileInputStream\n" + s
    if "import java.util.Properties" not in s:
        s = "import java.util.Properties\n" + s
    block = '''
    signingConfigs {
        create("release") {
            val props = Properties()
            val f = rootProject.file("keystore.properties")
            if (f.exists()) {
                props.load(FileInputStream(f))
                keyAlias = props["keyAlias"] as String
                keyPassword = props["password"] as String
                storeFile = file(props["storeFile"] as String)
                storePassword = props["password"] as String
            }
        }
    }
'''
    marker = "android {\n"
    assert marker in s, "no se encontró el bloque android {"
    s = s.replace(marker, marker + block, 1)
    rel = 'getByName("release") {\n'
    assert rel in s, "no se encontró buildTypes release"
    s = s.replace(rel, rel + '            if (rootProject.file("keystore.properties").exists()) {\n'
                         '                signingConfig = signingConfigs.getByName("release")\n'
                         '            }\n', 1)

gradle.write_text(s, encoding="utf-8")
print(s)
