from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import Invitacion, User


class UserCreation(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'email', 'nombre', 'role')
        field_classes = {}


class UserChange(UserChangeForm):
    class Meta:
        model = User
        fields = (
            'username',
            'email',
            'nombre',
            'role',
            'is_active',
            'is_staff',
            'is_superuser',
        )
        field_classes = {}


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UserChange
    add_form = UserCreation
    ordering = ('username',)
    list_display = ('username', 'email', 'nombre', 'role', 'is_active')
    search_fields = ('username', 'email', 'nombre')
    readonly_fields = ('last_login',)
    fieldsets = (
        (None, {'fields': ('username', 'email', 'password')}),
        ('Persona', {'fields': ('nombre', 'role', 'is_active')}),
        ('Acceso interno', {'fields': ('is_staff', 'is_superuser', 'last_login')}),
    )
    add_fieldsets = (
        (None, {'fields': ('username', 'email', 'nombre', 'role', 'password1', 'password2')}),
    )
    filter_horizontal = ()


@admin.register(Invitacion)
class InvitacionAdmin(admin.ModelAdmin):
    list_display = ('user', 'expira', 'usado', 'creado')
    readonly_fields = ('user', 'token_hash', 'expira', 'usado', 'creado')

    def has_add_permission(self, request):
        return False
