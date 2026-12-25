# NetHunter WatchFace

[English](README.md) | **Українська**

Циферблат Kali NetHunter для круглих годинників на Wear OS. Зроблений на Watch Face Format v1
(лише ресурси, без коду), розроблявся і перевірявся на Mobvoi **TicWatch Pro 5** (466×466).

![Циферблат і його режим AOD](docs/screenshots/hero.png)

## Можливості

- ASCII-дракон Kali, згенерований із кадру завантажувальної анімації NetHunter.
- Годинник матричним шрифтом 5×7 із тьмяними «незасвіченими» пікселями, як на РК-екрані.
- Дата і блок у стилі промпту Kali: пульс, кроки, погода й заряд (із системних джерел даних; на TicWatch пульс - останній вимір Mobvoi Health, приблизно раз на 10 хвилин).
- Кільце хвилинних позначок і короткі стрілки по краю (можна вимкнути).
- Режим AOD: лише великий годинник і дата по центру, щоб екран лишався темним.
- Налаштування (затиснути циферблат, далі кнопка налаштувань):
  - **Colour theme**: Kali, Matrix, Amber, Dracula, Cyber, Mono.
  - **Hands**: увімкнути або вимкнути стрілки.
  - **Dragon**: Standard, Brighter або Bright bold. Останні два краще видно вдень.

![Колірні теми](docs/screenshots/themes.png)

![Стилі дракона: Standard, Brighter, Bright bold](docs/screenshots/dragon.png)

Зображення циферблата це рендери з генератора, який малює ту саму розкладку, що й годинник
(із прикладовими даними замість справжніх показників). Знімок режиму AOD зроблено з годинника.

## Встановлення

1. Завантажити `NetHunter-WatchFace-*.apk` з [Releases](../../releases).
2. Встановити через adb: `adb install NetHunter-WatchFace-1.1.apk`.
3. На годиннику: затиснути поточний циферблат, прогорнути до **NetHunter Term** і вибрати його.

Потрібен Wear OS 4 або новіший (Watch Face Format v1).

## Збірка

Потрібні Python 3 з Pillow і fontTools та Android SDK (build-tools і платформа 33+).

```bash
pip install pillow fonttools
./build.sh            # -> dist/nethunter-watchface.apk
```

`build.sh` генерує шрифти, `watchface.xml` і прев'ю (`tools/`), потім пакує й підписує APK через
`aapt2`, `zipalign` і `apksigner`. Підписує ключем `~/.android/debug.keystore`, якщо не задано
`KEYSTORE` і `KEYSTORE_PASS`. SDK береться з `ANDROID_HOME`.

Розкладка, теми і стилі дракона задаються в `tools/gen_watchface.py`.

## Пов'язані репозиторії

- [ticwatch-pro5-nethunter](https://github.com/flesh91/ticwatch-pro5-nethunter): Kali NetHunter на
  TicWatch Pro 5 (монітор-режим і ін'єкція Wi-Fi, Bluetooth, chroot Kali).
- [NetHunter-Terminal-Wear](https://github.com/flesh91/NetHunter-Terminal-Wear): термінал NetHunter,
  адаптований під круглий екран.
- [NetHunter-App-Wear](https://github.com/flesh91/NetHunter-App-Wear): застосунок NetHunter, адаптований
  під круглий екран.

## Ліцензія

MIT, див. [LICENSE](LICENSE). Шрифт Fira Code поширюється за SIL Open Font License 1.1
([fonts-src/OFL.txt](fonts-src/OFL.txt)). Kali Linux, Kali NetHunter і дракон Kali є торговими
марками OffSec; це неофіційний проєкт спільноти.
