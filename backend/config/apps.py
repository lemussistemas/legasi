from django.apps import AppConfig


class ProjectConfig(AppConfig):
    name = 'config'
    label = 'project'
    verbose_name = 'Espacio'

    def ready(self):
        from . import checks  # noqa: F401
