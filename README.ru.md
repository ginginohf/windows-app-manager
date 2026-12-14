<p align="center"><img src="icon.svg" width="96" alt="Значок Windows App Manager"></p>

# Windows App Manager

[English](README.md) | **Русский** · [Руководство](docs/USER_GUIDE.ru.md) · [Сборка и тесты](docs/DEVELOPMENT.md) · [Изменения](CHANGELOG.md) · [MIT](LICENSE)

**Запускайте Windows-программы прямо из меню KDE.** Для каждой игры можно выбрать свою версию Wine, установить библиотеки и сохранить рабочее окружение перед обновлением.

[Скачать DEB 1.0.2](https://github.com/ginginohf/windows-app-manager/releases/download/v1.0.2/windows-app-manager_1.0.2_amd64.deb) · [SHA-256](https://github.com/ginginohf/windows-app-manager/releases/download/v1.0.2/SHA256SUMS) · [Описание релиза](https://github.com/ginginohf/windows-app-manager/releases/tag/v1.0.2)

![Библиотека приложений в KDE Plasma](docs/screenshots/tiles.png)

## Установка на Ubuntu 26.04 LTS

Пакет рассчитан на **amd64 и KDE Plasma**. Скачайте DEB и SHA256SUMS в одну папку, откройте в ней терминал и выполните команду.

```sh
sha256sum -c SHA256SUMS && sudo apt install ./windows-app-manager_1.0.2_amd64.deb
```

Откройте **Windows App Manager** в меню KDE. Интерфейс по умолчанию русский. Английский перевод частичный.

## Возможности

- **Установка и импорт.** Перетащите EXE или MSI в окно. Для готовой игры выберите основной EXE в её папке. Исходные файлы останутся на месте.
- **Ярлыки KDE.** Запускайте приложения при закрытом менеджере. Открывайте установщики через контекстное меню Dolphin или добавляйте существующие SH и Desktop.
- **Wine и Proton.** Выбирайте сборку отдельно для каждой записи. Для GE-Proton нужен UMU Launcher. Доступны DXVK, VKD3D-Proton и WineD3D.
- **Диагностика.** Проверьте библиотеки и журналы, подтвердите предложенные исправления или экспортируйте отчёт в TXT и JSON.
- **Восстановление.** Сохраните снимок внутреннего префикса перед изменениями. Внешние файлы и сохранения скопируйте отдельно.

![Список программ](docs/screenshots/library.png)

## Ограничения

Wine имеет доступ к файлам пользователя. Запускайте только проверенные программы. Для собственного префикса Wine под X11 можно ограничить доступ через Bubblewrap. Загрузка компонентов и первая подготовка Proton могут потребовать интернета.

На Ubuntu 26.04 с NVIDIA проверен доступ к дисплею из Bubblewrap в KDE Wayland через XWayland и в сеансе RDP под X11. AMD, Intel и игры DirectX 12 отдельно не проверялись.

## Удаление и лицензия

Команда `sudo apt remove windows-app-manager` удаляет менеджер и сохраняет пользовательскую библиотеку.

Для собственного кода и документации проекта действует [MIT](LICENSE). У системных зависимостей свои лицензии. В частности, [PyQt6](https://pypi.org/project/PyQt6/) распространяется по GPLv3 или коммерческой лицензии. Пакет не включает сам PyQt6 и Wine.
