from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.users.models import Role


class Command(BaseCommand):
    help = '初始化系统角色数据'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('开始初始化系统角色数据...'))
        
        roles_data = [
            {
                'name': Role.RoleName.ADMIN,
                'description': '系统管理员，拥有系统所有权限',
                'permissions': {
                    'user': ['view', 'create', 'edit', 'delete'],
                    'project': ['view', 'create', 'edit', 'delete', 'approve'],
                    'budget': ['view', 'create', 'edit', 'delete', 'approve'],
                    'deliverable': ['view', 'create', 'edit', 'delete', 'approve'],
                    'resource': ['view', 'create', 'edit', 'delete', 'approve'],
                    'notification': ['view', 'create', 'edit', 'delete'],
                }
            },
            {
                'name': Role.RoleName.PM,
                'description': '项目经理，负责项目管理和团队协调',
                'permissions': {
                    'user': ['view'],
                    'project': ['view', 'create', 'edit', 'approve'],
                    'budget': ['view', 'create', 'edit'],
                    'deliverable': ['view', 'create', 'edit', 'approve'],
                    'resource': ['view', 'create', 'edit', 'approve'],
                    'notification': ['view', 'create'],
                }
            },
            {
                'name': Role.RoleName.MEMBER,
                'description': '项目成员，参与项目任务和交付物工作',
                'permissions': {
                    'user': ['view'],
                    'project': ['view'],
                    'budget': ['view'],
                    'deliverable': ['view', 'create', 'edit'],
                    'resource': ['view', 'create', 'edit'],
                    'notification': ['view'],
                }
            },
            {
                'name': Role.RoleName.GUEST,
                'description': '访客，仅有查看权限',
                'permissions': {
                    'user': [],
                    'project': ['view'],
                    'budget': [],
                    'deliverable': ['view'],
                    'resource': ['view'],
                    'notification': ['view'],
                }
            },
        ]
        
        created_count = 0
        updated_count = 0
        
        for role_data in roles_data:
            role, created = Role.objects.update_or_create(
                name=role_data['name'],
                defaults={
                    'description': role_data['description'],
                    'permissions': role_data['permissions'],
                    'is_deleted': False
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  创建角色: {role.get_name_display()}')
                )
            else:
                updated_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  更新角色: {role.get_name_display()}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n角色数据初始化完成: 创建 {created_count} 个，更新 {updated_count} 个'
            )
        )
