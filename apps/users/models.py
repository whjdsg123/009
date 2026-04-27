from django.db import models
from django.contrib.auth.models import AbstractUser
from apps.core.models import BaseModel


class Role(BaseModel):
    class RoleName(models.TextChoices):
        ADMIN = 'admin', '系统管理员'
        PM = 'pm', '项目经理'
        MEMBER = 'member', '项目成员'
        GUEST = 'guest', '访客'

    name = models.CharField(
        max_length=50,
        choices=RoleName.choices,
        unique=True,
        verbose_name='角色名称'
    )
    description = models.TextField(blank=True, null=True, verbose_name='角色描述')
    permissions = models.JSONField(default=dict, verbose_name='权限配置')

    class Meta:
        db_table = 'role'
        verbose_name = '角色'
        verbose_name_plural = '角色管理'

    def __str__(self):
        return self.get_name_display()


class User(AbstractUser):
    class Gender(models.TextChoices):
        MALE = 'male', '男'
        FEMALE = 'female', '女'
        OTHER = 'other', '其他'

    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='手机号')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True, verbose_name='头像')
    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        default=Gender.OTHER,
        verbose_name='性别'
    )
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name='部门')
    position = models.CharField(max_length=100, blank=True, null=True, verbose_name='职位')
    role = models.ForeignKey(
        Role,
        on_delete=models.SET_NULL,
        null=True,
        related_name='users',
        verbose_name='角色'
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'user'
        verbose_name = '用户'
        verbose_name_plural = '用户管理'

    def __str__(self):
        return self.username

    @property
    def is_admin(self):
        return self.role and self.role.name == Role.RoleName.ADMIN

    @property
    def is_pm(self):
        return self.role and self.role.name == Role.RoleName.PM

    @property
    def is_member(self):
        return self.role and self.role.name == Role.RoleName.MEMBER
