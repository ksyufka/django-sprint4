# Блогикум. Часть 3. Формы в Django

Публикации с изображениями, комментарии, регистрация и профили,
постраничный вывод, страницы ошибок. Отложенные и снятые с публикации
посты видны только своим авторам. Письма в режиме разработки записываются
на диск, а не отправляются по сети.

## Запуск

Нужен Python 3.12. Создайте и активируйте виртуальное окружение
(`py -3.12 -m venv venv` в Windows, `python3.12 -m venv venv` в Linux/macOS).
Затем из корня проекта:

```sh
python -m pip install -r requirements.txt
python blogicum/manage.py migrate
python blogicum/manage.py runserver
```

Изображения хранятся в `blogicum/media/`, письма — в `blogicum/sent_emails/`.
Настройки проекта предназначены для локальной разработки. Чтобы сессии
сохранялись после перезапуска, задайте переменную окружения
`DJANGO_SECRET_KEY` со своим секретным значением.

## Проверка

```sh
python -m pytest
python -m flake8 blogicum
python blogicum/manage.py check
```
