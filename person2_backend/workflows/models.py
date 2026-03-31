from django.conf import settings
from django.db import models


class WorkflowStatus(models.TextChoices):
	ASSIGNED = 'assigned', 'Assigned'
	IN_PROGRESS = 'in_progress', 'In Progress'
	SUBMITTED = 'submitted', 'Submitted'
	CHANGES_REQUESTED = 'changes_requested', 'Changes Requested'
	APPROVED = 'approved', 'Approved'
	PDF_GENERATED = 'pdf_generated', 'PDF Generated'


class Department(models.Model):
	name = models.CharField(max_length=120, unique=True)
	hod = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='hod_departments',
	)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	def __str__(self):
		return self.name


class Course(models.Model):
	code = models.CharField(max_length=20, unique=True)
	title = models.CharField(max_length=200)
	department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='courses')
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['code']

	def __str__(self):
		return f'{self.code} - {self.title}'


class FacultyCourseAssignment(models.Model):
	course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='assignments')
	faculty = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name='course_assignments',
	)
	assigned_by = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.SET_NULL,
		null=True,
		related_name='created_assignments',
	)
	is_active = models.BooleanField(default=True)
	assigned_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		constraints = [
			models.UniqueConstraint(
				fields=['course'],
				condition=models.Q(is_active=True),
				name='unique_active_assignment_per_course',
			)
		]
		ordering = ['-assigned_at']

	def __str__(self):
		return f'{self.course.code} -> {self.faculty.username}'


class CourseSubmission(models.Model):
	assignment = models.ForeignKey(
		FacultyCourseAssignment,
		on_delete=models.CASCADE,
		related_name='submissions',
	)
	submitted_by = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.CASCADE,
		related_name='course_submissions',
	)
	content = models.JSONField(default=dict, blank=True)
	version = models.PositiveIntegerField(default=1)
	status = models.CharField(
		max_length=32,
		choices=WorkflowStatus.choices,
		default=WorkflowStatus.ASSIGNED,
	)
	rejection_comment = models.TextField(blank=True)
	submitted_at = models.DateTimeField(null=True, blank=True)
	reviewed_by = models.ForeignKey(
		settings.AUTH_USER_MODEL,
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='reviewed_submissions',
	)
	reviewed_at = models.DateTimeField(null=True, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	class Meta:
		ordering = ['-updated_at']

	def __str__(self):
		return f'Submission #{self.pk} ({self.status})'


class ApprovalActionLog(models.Model):
	ACTION_ASSIGN = 'assign'
	ACTION_REASSIGN = 'reassign'
	ACTION_APPROVE = 'approve'
	ACTION_REJECT = 'reject'

	ACTION_CHOICES = (
		(ACTION_ASSIGN, 'Assign'),
		(ACTION_REASSIGN, 'Reassign'),
		(ACTION_APPROVE, 'Approve'),
		(ACTION_REJECT, 'Reject'),
	)

	submission = models.ForeignKey(
		CourseSubmission,
		on_delete=models.CASCADE,
		related_name='action_logs',
		null=True,
		blank=True,
	)
	assignment = models.ForeignKey(
		FacultyCourseAssignment,
		on_delete=models.CASCADE,
		related_name='action_logs',
		null=True,
		blank=True,
	)
	action = models.CharField(max_length=20, choices=ACTION_CHOICES)
	actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
	comment = models.TextField(blank=True)
	previous_status = models.CharField(max_length=32, blank=True)
	new_status = models.CharField(max_length=32, blank=True)
	created_at = models.DateTimeField(auto_now_add=True)

	class Meta:
		ordering = ['-created_at']

	def __str__(self):
		return f'{self.action} by {self.actor_id or "unknown"}'
