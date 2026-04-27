from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.notifications.services import ReminderService
import json


class Command(BaseCommand):
    help = '执行所有定时提醒任务'

    def add_arguments(self, parser):
        parser.add_argument(
            '--type',
            type=str,
            default='all',
            help='指定提醒类型: all, milestone, task, deliverable, budget, resource'
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='试运行模式，不实际发送通知'
        )

    def handle(self, *args, **options):
        reminder_type = options['type']
        dry_run = options['dry_run']
        
        self.stdout.write(
            self.style.SUCCESS(f'[{timezone.now().strftime("%Y-%m-%d %H:%M:%S")}] 开始执行定时提醒任务...')
        )
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('试运行模式，不会实际发送通知')
            )
        
        results = {}
        
        if reminder_type in ['all', 'milestone']:
            self.stdout.write('检查里程碑提醒...')
            try:
                milestone_results = ReminderService.check_milestone_reminders()
                results['milestone_reminders'] = milestone_results
                self.stdout.write(
                    self.style.SUCCESS(f'  里程碑提醒: 处理了 {len(milestone_results)} 条')
                )
            except Exception as e:
                self.stderr.write(
                    self.style.ERROR(f'  里程碑提醒执行失败: {str(e)}')
                )
        
        if reminder_type in ['all', 'task']:
            self.stdout.write('检查任务逾期...')
            try:
                task_results = ReminderService.check_task_overdue()
                results['task_overdue'] = task_results
                self.stdout.write(
                    self.style.SUCCESS(f'  任务逾期: 处理了 {len(task_results)} 条')
                )
            except Exception as e:
                self.stderr.write(
                    self.style.ERROR(f'  任务逾期检查失败: {str(e)}')
                )
        
        if reminder_type in ['all', 'deliverable']:
            self.stdout.write('检查交付物待审...')
            try:
                deliverable_results = ReminderService.check_deliverable_review()
                results['deliverable_review'] = deliverable_results
                self.stdout.write(
                    self.style.SUCCESS(f'  交付物待审: 处理了 {len(deliverable_results)} 条')
                )
            except Exception as e:
                self.stderr.write(
                    self.style.ERROR(f'  交付物待审检查失败: {str(e)}')
                )
        
        if reminder_type in ['all', 'budget']:
            self.stdout.write('检查预算预警...')
            try:
                budget_results = ReminderService.check_budget_alerts()
                results['budget_alerts'] = budget_results
                self.stdout.write(
                    self.style.SUCCESS(f'  预算预警: 处理了 {len(budget_results)} 条')
                )
            except Exception as e:
                self.stderr.write(
                    self.style.ERROR(f'  预算预警检查失败: {str(e)}')
                )
        
        if reminder_type in ['all', 'resource']:
            self.stdout.write('检查资源预约提醒...')
            try:
                resource_results = ReminderService.check_resource_reservation_reminder()
                results['resource_reminders'] = resource_results
                self.stdout.write(
                    self.style.SUCCESS(f'  资源预约提醒: 处理了 {len(resource_results)} 条')
                )
            except Exception as e:
                self.stderr.write(
                    self.style.ERROR(f'  资源预约提醒检查失败: {str(e)}')
                )
        
        results['run_at'] = timezone.now().isoformat()
        
        self.stdout.write(
            self.style.SUCCESS(f'\n[{timezone.now().strftime("%Y-%m-%d %H:%M:%S")}] 定时提醒任务执行完成')
        )
        self.stdout.write(
            self.style.SUCCESS(f'执行结果: {json.dumps(results, ensure_ascii=False, indent=2)}')
        )
        
        return results
