from http.client import responses
import re
import requests
import json
import os
from tqdm import tqdm


def sanitize_filename(text: str, max_length: int = 10) -> str:
    text = re.sub(r'[\\/*?:"<>|+-.,]', '', text)
    text = re.sub(r'\s+', '_', text.strip())
    if len(text) > max_length:
        text = text[:max_length]
    return text


def create_folder(token: str, folder_name: str):
    url = 'https://cloud-api.yandex.net/v1/disk/resources'
    headers = {'Authorization': f'OAuth {token}'}
    params = {'path': folder_name}

    try:
        response = requests.get(url, headers=headers, params=params)
        if response.status_code == 404:
            response = requests.put(url, headers=headers, params=params)
            response.raise_for_status()
            print(f'Папка {folder_name} создана')
        return True
    except requests.exceptions.RequestException as e:
        print(f'Ошибка при создании папки: {e}')
        return False


def upload_to_YDisk(token: str, file_path: str, save_path: str):
    file_info = {
        'filename': os.path.basename(file_path),
        'path': save_path,
        'size': os.path.getsize(file_path)
    }

    try:
        upload_url = 'https://cloud-api.yandex.net/v1/disk/resources/upload'
        headers = {'Authorization': f'OAuth {token}'}
        params = {'path': save_path, 'overwrite': 'true'}

        response = requests.get(upload_url, headers=headers, params=params)

        if response.status_code == 409:
            print(f'Файл {save_path} уже существует и будет перезаписан')
            response = requests.get(
                upload_url, headers=headers, params={
                    'path': save_path, 'overwrite': 'true'})

        response.raise_for_status()
        href = response.json().get('href', '')

        file_size = os.path.getsize(file_path)
        with open(file_path, 'rb') as f:
            with tqdm(total=file_size, unit='B', unit_scale=True,
                      desc=f"Загрузка {os.path.basename(file_path)}") as pbar:
                for chunk in iter(lambda: f.read(8192), b''):
                    requests.put(href, data=chunk)
                    pbar.update(len(chunk))

        print(f'Файл {save_path} успешно загружен')

    except requests.exceptions.RequestException as e:
        print(f'Ошибка при загрузке: {e}')

    return file_info


def save_to_json(data: dict, filename: str = 'backup_info.json'):
    try:
        if os.path.exists(filename):
            with open(filename, 'r') as f:
                existing_data = json.load(f)
            if isinstance(existing_data, list):
                existing_data.append(data)
                data_to_save = existing_data
            else:
                data_to_save = [existing_data, data]
        else:
            data_to_save = [data]

        with open(filename, 'w') as f:
            json.dump(data_to_save, f, indent=4, ensure_ascii=False)

        print(f'Информация сохранена в {filename}')
    except Exception as e:
        print(f'Ошибка при сохранении JSON: {e}')



try:
    text = input('Введите текст для картинки: ')
    token = input('Ваш токен Яндекс.Диска: ')
    folder_name = 'SPD_132'
    filename = f'{sanitize_filename(text)}.jpg'
    save_path = f"{folder_name}/{filename}"

    # Получаем картинку
    url = f'https://cataas.com/cat/cute/says/{text}'
    params = {'fontSize': 65, 'fontColor': 'white'}

    response = requests.get(url, params=params)
    response.raise_for_status()

    # Сохраняем локально
    with open(filename, 'wb') as f:
        f.write(response.content)
    print(f'Картинка сохранена как {filename}')

    # Работа с Яндекс.Диском
    if create_folder(token, folder_name):
        file_info = upload_to_YDisk(token, filename, save_path)
        save_to_json(file_info)

except Exception as e:
    print(f'Ошибка: {e}')
