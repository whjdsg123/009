from django.core.management.base import BaseCommand
from django.core.management import call_command
from django.contrib.auth import get_user_model
from django.utils import timezone


User = get_user_model()


class Command(BaseCommand):
    help = '初始化系统：创建数据库表、初始化基础数据、创建管理员用户'

    def add_arguments(self, parser):
        parser.add_argument(
            '--no-migrate',
            action='store_true',
            help='跳过数据库迁移'
        )
        parser.add_argument(
            '--no-data',
            action='store_true',
            help='跳过基础数据初始化'
        )
        parser.add_argument(
            '--no-admin',
            action='store_true',
            help='跳过管理员用户创建'
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS('系统初始化开始'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        
        if not options['no_migrate']:
            self.stdout.write('\n' + self.style.WARNING('1. 执行数据库迁移...'))
            try:
                call_command('makemigrations', verbosity=1)
                call_command('migrate', verbosity=1)
                self.stdout.write(self.style.SUCCESS('   数据库迁移完成'))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f'   数据库迁移失败: {str(e)}'))
                return
        
        if not options['no_data']:
            self.stdout.write('\n' + self.style.WARNING('2. 初始化基础数据...'))
            
            try:
                self.stdout.write('   初始化系统角色...')
                call_command('init_roles', verbosity=1)
            except Exception as e:
                self.stderr.write(self.style.ERROR(f'   角色初始化失败: {str(e)}'))
            
            try:
                self.stdout.write('   初始化成本科目...')
                call_command('init_categories', verbosity=1)
            except Exception as e:
                self.stderr.write(self.style.ERROR(f'   成本科目初始化失败: {str(e)}'))
        
        if not options['no_admin']:
            self.stdout.write('\n' + self.style.WARNING('3. 创建管理员用户...'))
            
            try:
                admin_email = 'admin@example.com'
                admin_username = 'admin'
                admin_password = 'admin123'
                
                if User.objects.filter(username=admin_username).exists():
                    self.stdout.write(self.style.SUCCESS(f'   管理员用户 {admin_username} 已存在'))
                else:
                    admin_user = User.objects.create_superuser(
                        username=admin_username,
                        email=admin_email,
                        password=admin_password
                    )
                    admin_user.is_staff = True
                    admin_user.is_active = True
                    admin_user.save()
                    
                    self.stdout.write(self.style.SUCCESS(f'   管理员用户创建成功'))
                    self.stdout.write(self.style.WARNING(f'   用户名: {admin_username}'))
                    self.stdout.write(self.style.WARNING(f'   密码: {admin_password}'))
                    self.stdout.write(self.style.WARNING(f'   请登录后立即修改密码！'))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f'   管理员用户创建失败: {str(e)}'))
        
        self.stdout.write('\n' + self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS('系统初始化完成'))
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write('')
        self.stdout.write(self.style.WARNING('快速启动命令:'))
        self.stdout.write('   后端: python manage.py runserver')
        self.stdout.write('   前端: cd frontend && npm run dev')
        self.stdout.write('')
        self.stdout.write(self.style.WARNING('定时提醒命令:'))
        self.stdout.write('   python manage.py run_reminders')
        self.stdout.write('   建议使用 cron 或 Celery 定时执行')
