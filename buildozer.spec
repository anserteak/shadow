[app]
# 你的应用名称和包名
title = Gomoku AI
package.name = gomokuai
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
# 依赖，只需要 python3 和 kivy
requirements = python3,kivy
android.api = 31
orientation = portrait
fullscreen = 0

[buildozer]
log_level = 2
warn_on_root = 1
