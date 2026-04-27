from django.core.management.base import BaseCommand
from django.utils import timezone
from apps.budgets.models import CostCategory


class Command(BaseCommand):
    help = '初始化成本科目数据'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('开始初始化成本科目数据...'))
        
        categories_data = [
            {
                'code': '001',
                'name': '人力成本',
                'category_type': CostCategory.Type.PERSONNEL,
                'description': '项目人力相关成本，包括员工工资、奖金、福利等',
                'sort_order': 1
            },
            {
                'code': '001-001',
                'name': '员工薪酬',
                'category_type': CostCategory.Type.PERSONNEL,
                'description': '员工基本工资、绩效工资、奖金等',
                'sort_order': 2
            },
            {
                'code': '001-002',
                'name': '员工福利',
                'category_type': CostCategory.Type.PERSONNEL,
                'description': '员工福利、社保、公积金等',
                'sort_order': 3
            },
            {
                'code': '001-003',
                'name': '加班费',
                'category_type': CostCategory.Type.PERSONNEL,
                'description': '员工加班费用',
                'sort_order': 4
            },
            {
                'code': '002',
                'name': '设备成本',
                'category_type': CostCategory.Type.EQUIPMENT,
                'description': '设备采购、租赁、维护等相关成本',
                'sort_order': 5
            },
            {
                'code': '002-001',
                'name': '设备采购',
                'category_type': CostCategory.Type.EQUIPMENT,
                'description': '设备采购费用',
                'sort_order': 6
            },
            {
                'code': '002-002',
                'name': '设备租赁',
                'category_type': CostCategory.Type.EQUIPMENT,
                'description': '设备租赁费用',
                'sort_order': 7
            },
            {
                'code': '002-003',
                'name': '设备维护',
                'category_type': CostCategory.Type.EQUIPMENT,
                'description': '设备维护、保养费用',
                'sort_order': 8
            },
            {
                'code': '003',
                'name': '材料成本',
                'category_type': CostCategory.Type.MATERIAL,
                'description': '项目所需原材料、耗材等成本',
                'sort_order': 9
            },
            {
                'code': '003-001',
                'name': '原材料',
                'category_type': CostCategory.Type.MATERIAL,
                'description': '项目所需原材料',
                'sort_order': 10
            },
            {
                'code': '003-002',
                'name': '易耗品',
                'category_type': CostCategory.Type.MATERIAL,
                'description': '办公易耗品、实验耗材等',
                'sort_order': 11
            },
            {
                'code': '004',
                'name': '服务成本',
                'category_type': CostCategory.Type.SERVICE,
                'description': '外包服务、技术咨询等相关成本',
                'sort_order': 12
            },
            {
                'code': '004-001',
                'name': '外包服务',
                'category_type': CostCategory.Type.SERVICE,
                'description': '外包服务费用',
                'sort_order': 13
            },
            {
                'code': '004-002',
                'name': '技术咨询',
                'category_type': CostCategory.Type.SERVICE,
                'description': '技术咨询、专家服务等',
                'sort_order': 14
            },
            {
                'code': '004-003',
                'name': '云服务',
                'category_type': CostCategory.Type.SERVICE,
                'description': '云计算服务、存储服务等',
                'sort_order': 15
            },
            {
                'code': '005',
                'name': '差旅成本',
                'category_type': CostCategory.Type.TRAVEL,
                'description': '员工出差相关成本',
                'sort_order': 16
            },
            {
                'code': '005-001',
                'name': '交通费',
                'category_type': CostCategory.Type.TRAVEL,
                'description': '机票、火车票、出租车等交通费用',
                'sort_order': 17
            },
            {
                'code': '005-002',
                'name': '住宿费',
                'category_type': CostCategory.Type.TRAVEL,
                'description': '酒店住宿费用',
                'sort_order': 18
            },
            {
                'code': '005-003',
                'name': '餐饮费',
                'category_type': CostCategory.Type.TRAVEL,
                'description': '出差期间餐饮费用',
                'sort_order': 19
            },
            {
                'code': '006',
                'name': '办公成本',
                'category_type': CostCategory.Type.OFFICE,
                'description': '办公场地、设施等相关成本',
                'sort_order': 20
            },
            {
                'code': '006-001',
                'name': '场地租金',
                'category_type': CostCategory.Type.OFFICE,
                'description': '办公场地租金',
                'sort_order': 21
            },
            {
                'code': '006-002',
                'name': '水电费',
                'category_type': CostCategory.Type.OFFICE,
                'description': '办公用水电费用',
                'sort_order': 22
            },
            {
                'code': '006-003',
                'name': '网络通讯',
                'category_type': CostCategory.Type.OFFICE,
                'description': '网络、电话等通讯费用',
                'sort_order': 23
            },
            {
                'code': '007',
                'name': '其他成本',
                'category_type': CostCategory.Type.OTHER,
                'description': '其他未分类的项目成本',
                'sort_order': 24
            },
        ]
        
        created_count = 0
        updated_count = 0
        
        for cat_data in categories_data:
            category, created = CostCategory.objects.update_or_create(
                code=cat_data['code'],
                defaults={
                    'name': cat_data['name'],
                    'category_type': cat_data['category_type'],
                    'description': cat_data['description'],
                    'sort_order': cat_data['sort_order'],
                    'is_deleted': False
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  创建成本科目: {cat_data["code"]} - {cat_data["name"]}')
                )
            else:
                updated_count += 1
                self.stdout.write(
                    self.style.SUCCESS(f'  更新成本科目: {cat_data["code"]} - {cat_data["name"]}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n成本科目初始化完成: 创建 {created_count} 个，更新 {updated_count} 个'
            )
        )
