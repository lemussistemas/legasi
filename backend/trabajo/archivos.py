import re
from pathlib import Path

from rest_framework.exceptions import ValidationError

MAX_BYTES = 15 * 1024 * 1024
GENERICO = {'', 'application/octet-stream', 'binary/octet-stream'}
TIPOS = {
    '.pdf': 'application/pdf',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.txt': 'text/plain',
    '.csv': 'text/csv',
    '.doc': 'application/msword',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.xls': 'application/vnd.ms-excel',
    '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
}
ACEPTADOS = {
    '.pdf': {'application/pdf'},
    '.png': {'image/png'},
    '.jpg': {'image/jpeg'},
    '.jpeg': {'image/jpeg'},
    '.txt': {'text/plain'},
    '.csv': {'text/csv', 'text/plain', 'application/vnd.ms-excel'},
    '.doc': {'application/msword'},
    '.docx': {'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/zip'},
    '.xls': {'application/vnd.ms-excel'},
    '.xlsx': {'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/zip'},
    '.pptx': {'application/vnd.openxmlformats-officedocument.presentationml.presentation', 'application/zip'},
}


def nombre_visible(filename):
    raw = str(filename or '').replace('\\', '/').split('/')[-1].strip()
    cleaned = re.sub(r'[^\w.\- ]', '_', raw, flags=re.UNICODE).strip(' ._')
    return (cleaned or 'archivo')[:180]


def validar_archivo(archivo):
    if archivo.size <= 0:
        raise ValidationError({'archivo': 'El archivo está vacío.'})
    if archivo.size > MAX_BYTES:
        raise ValidationError({'archivo': 'El archivo pasa de 15 MB.'})
    nombre = nombre_visible(archivo.name)
    extension = Path(nombre).suffix.lower()
    if extension not in TIPOS:
        raise ValidationError({'archivo': 'Ese tipo de archivo no se puede subir.'})
    content_type = (getattr(archivo, 'content_type', '') or '').split(';')[0].strip().lower()
    if content_type not in ACEPTADOS[extension] and content_type not in GENERICO:
        raise ValidationError({'archivo': 'El archivo no coincide con su tipo.'})
    return nombre, extension
