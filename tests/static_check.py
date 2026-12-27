#!/usr/bin/env python3
"""Static smoke checks of src_ProCamera.
usage: static_check.py <src_dir> <test_dir> [<platform_dir>]
 - python syntax (ast) of the tools/*.py of src_ and of tools/df_validate.py of test_
 - platform .gitmodules: libs/firstparty/src_AudioEngine is the shared engine src_AudioEngine (folder named like its repo); no other engine nested
 - src_ has none of the per-platform files (Gradle, Java, scripts, manifests, nested core/); the platform repo (if given) holds src_ProCamera as a submodule
 - no secret files / passwords in clear / absolute home paths in the versioned part of src_ (submodule checkouts under libs/ are skipped)"""
import ast, pathlib, re, sys

src = pathlib.Path(sys.argv[1]); tst = pathlib.Path(sys.argv[2])
plat = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else None
bad = []

pys = sorted((src / "tools").glob("*.py")) + [tst / "tools" / "df_validate.py"]
for f in pys:
    try:
        ast.parse(f.read_text(), str(f)); print("ast ok", f.name)
    except Exception as e:
        bad.append(f"{f}: {e}")

gm = (src / ".gitmodules").read_text()
if not re.search(r'path = libs/firstparty/src_AudioEngine\s+url = https://github.com/minervarr/src_AudioEngine\.git', (plat / ".gitmodules").read_text()):
    bad.append(".gitmodules: libs/firstparty/src_AudioEngine must point to src_AudioEngine.git")
for forbidden in ("minervarr/audio_engine", "archive_engine", "vk_canvas", "Vk_Canvas_Lb_LAW"):
    if forbidden in gm:
        bad.append(f".gitmodules mentions {forbidden}")

for name in ("ESSENCE.tex", "LICENSE", "CMakeLists.txt"):
    if not (src / name).is_file():
        bad.append(f"src_ is missing {name}")
for p in src.rglob("*"):
    rel = p.relative_to(src)
    if rel.parts[0] in (".git", "libs") or not p.is_file():
        continue
    if p.suffix in (".gradle", ".java", ".kt", ".sh", ".bat", ".ps1", ".desktop") or p.name in ("AndroidManifest.xml", "gradlew"):
        bad.append(f"per-platform file inside src_: {rel}")
if (src / "core").exists() or (src / "camera").exists():
    bad.append("src_ has a core/ or camera/ wrapper folder")
if plat is not None:
    gp = plat / ".gitmodules"
    if not gp.is_file() or not re.search(r'path = src_ProCamera\s+url = \S*src_ProCamera', gp.read_text()):
        bad.append("platform repo: src_ProCamera must be a submodule")
    for f in ("settings.gradle", "camera/build.gradle", "camera/src/main/cpp/CMakeLists.txt", "camera/src/main/AndroidManifest.xml"):
        if not (plat / f).is_file():
            bad.append(f"platform repo is missing {f}")

skip_root = src / "libs"
for p in src.rglob("*"):
    if ".git" in p.relative_to(src).parts or not p.is_file():
        continue
    if skip_root in p.parents and "thirdparty" in p.parts and p.relative_to(src).parts[2] in ("flac","libebml","libmatroska","ncnn","rnnoise"):
        continue
    if skip_root in p.parents and p.relative_to(src).parts[1] == "firstparty":
        continue
    rel = p.relative_to(src)
    if {"build", ".gradle", ".cxx"} & set(rel.parts):   # build products of Gradle/CMake (git-ignored)
        continue
    if "libs" in rel.parts and p.suffix == ".so":
        continue
    if p.suffix in (".jks", ".keystore", ".pem", ".pk8") or p.name == "keystore.properties":
        bad.append(f"secret file in src_: {rel}"); continue
    if p.suffix in (".spv", ".bin", ".onnx", ".otf", ".pth", ".a", ".lib", ".so"):
        continue
    txt = p.read_text(errors="ignore")
    if "/home/" + "nerio" in txt:
        bad.append(f"absolute home path in {rel}")
    if re.search(r"(?<![\[\'\"])\b(storePassword|keyPassword)\s*[=:]?\s*['\"][^'\"]+['\"]", txt):
        bad.append(f"password in clear in {rel}")

if bad:
    print("FAIL:\n  " + "\n  ".join(bad)); sys.exit(1)
print("static_check OK")
