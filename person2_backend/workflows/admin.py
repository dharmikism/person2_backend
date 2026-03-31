from django.contrib import admin
from .models import ApprovalActionLog, Course, CourseSubmission, Department, FacultyCourseAssignment


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
	list_display = ('id', 'name', 'hod', 'created_at')
	search_fields = ('name',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
	list_display = ('id', 'code', 'title', 'department', 'created_at')
	search_fields = ('code', 'title')
	list_filter = ('department',)


@admin.register(FacultyCourseAssignment)
class FacultyCourseAssignmentAdmin(admin.ModelAdmin):
	list_display = ('id', 'course', 'faculty', 'is_active', 'assigned_by', 'assigned_at')
	list_filter = ('is_active',)
	search_fields = ('course__code', 'faculty__username')


@admin.register(CourseSubmission)
class CourseSubmissionAdmin(admin.ModelAdmin):
	list_display = ('id', 'assignment', 'status', 'version', 'submitted_at', 'reviewed_at')
	list_filter = ('status',)
	search_fields = ('assignment__course__code', 'assignment__faculty__username')


@admin.register(ApprovalActionLog)
class ApprovalActionLogAdmin(admin.ModelAdmin):
	list_display = ('id', 'action', 'actor', 'submission', 'assignment', 'created_at')
	list_filter = ('action',)
