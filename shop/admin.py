from django.contrib import admin

from .models import (
    Article,
    Client,
    CompanyInfo,
    Employee,
    GlossaryTerm,
    Master,
    Order,
    OrderService,
    Partner,
    PromoCode,
    RepairCategory,
    RepairObject,
    Review,
    Service,
    ServicePart,
    ServiceType,
    SparePart,
    Specialization,
    Vacancy,
)


class ServicePartInline(admin.TabularInline):
    model = ServicePart
    extra = 1


class OrderServiceInline(admin.TabularInline):
    model = OrderService
    extra = 1


@admin.register(RepairCategory)
class RepairCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']


@admin.register(ServiceType)
class ServiceTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'category']
    list_filter = ['category']
    search_fields = ['name']


@admin.register(Specialization)
class SpecializationAdmin(admin.ModelAdmin):
    list_display = ['name']


@admin.register(SparePart)
class SparePartAdmin(admin.ModelAdmin):
    list_display = ['name', 'unit', 'price', 'stock']
    search_fields = ['name']
    list_filter = ['unit']


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'service_type', 'price', 'duration_days']
    list_filter = ['service_type__category', 'service_type']
    search_fields = ['name']
    inlines = [ServicePartInline]


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'birth_date', 'age']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'phone']


@admin.register(Master)
class MasterAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'birth_date']
    filter_horizontal = ['specializations']
    search_fields = ['user__username', 'user__first_name']


@admin.register(RepairObject)
class RepairObjectAdmin(admin.ModelAdmin):
    list_display = ['client', 'item_type', 'description']
    list_filter = ['item_type']
    search_fields = ['description', 'client__user__username']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'client', 'master', 'status', 'created_at', 'total_price']
    list_filter = ['status', 'created_at', 'master']
    search_fields = ['client__user__username', 'client__user__first_name']
    inlines = [OrderServiceInline]
    list_editable = ['status']
    date_hierarchy = 'created_at'


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ['title', 'published_at']
    search_fields = ['title']
    date_hierarchy = 'published_at'


@admin.register(GlossaryTerm)
class GlossaryTermAdmin(admin.ModelAdmin):
    list_display = ['question', 'added_at']
    search_fields = ['question']


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ['name', 'position', 'phone', 'email']
    search_fields = ['name', 'position']


@admin.register(Vacancy)
class VacancyAdmin(admin.ModelAdmin):
    list_display = ['title', 'salary', 'created_at', 'is_active']
    list_filter = ['is_active']
    list_editable = ['is_active']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'rating', 'created_at']
    list_filter = ['rating']
    search_fields = ['user__username', 'text']


@admin.register(PromoCode)
class PromoCodeAdmin(admin.ModelAdmin):
    list_display = ['code', 'discount_percent', 'valid_from', 'valid_to', 'is_archive', 'is_active']
    list_filter = ['is_archive']
    list_editable = ['is_archive']
    search_fields = ['code']


@admin.register(CompanyInfo)
class CompanyInfoAdmin(admin.ModelAdmin):
    list_display = ['name', 'phone', 'email']


@admin.register(Partner)
class PartnerAdmin(admin.ModelAdmin):
    list_display = ['name', 'website', 'order']
    list_editable = ['order']
