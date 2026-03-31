from django.contrib.auth.models import User
from rest_framework import serializers

from .models import (
    ApprovalActionLog,
    Course,
    CourseSubmission,
    FacultyCourseAssignment,
    WorkflowStatus,
)


class AssignmentCreateSerializer(serializers.Serializer):
    course_id = serializers.IntegerField()
    faculty_id = serializers.IntegerField()

    def validate_course_id(self, value):
        if not Course.objects.filter(id=value).exists():
            raise serializers.ValidationError('Course not found.')
        return value

    def validate_faculty_id(self, value):
        try:
            user = User.objects.get(id=value)
        except User.DoesNotExist as exc:
            raise serializers.ValidationError('Faculty user not found.') from exc

        if not user.groups.filter(name='FACULTY').exists():
            raise serializers.ValidationError('Selected user is not in FACULTY group.')
        return value


class AssignmentListSerializer(serializers.ModelSerializer):
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    faculty_username = serializers.CharField(source='faculty.username', read_only=True)

    class Meta:
        model = FacultyCourseAssignment
        fields = [
            'id',
            'course',
            'course_code',
            'course_title',
            'faculty',
            'faculty_username',
            'is_active',
            'assigned_at',
            'updated_at',
        ]


class CourseSubmissionListSerializer(serializers.ModelSerializer):
    course_code = serializers.CharField(source='assignment.course.code', read_only=True)
    course_title = serializers.CharField(source='assignment.course.title', read_only=True)
    faculty_username = serializers.CharField(source='assignment.faculty.username', read_only=True)

    class Meta:
        model = CourseSubmission
        fields = [
            'id',
            'assignment',
            'course_code',
            'course_title',
            'faculty_username',
            'version',
            'status',
            'submitted_at',
            'updated_at',
            'rejection_comment',
        ]


class HODDecisionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=['approve', 'reject'])
    comment = serializers.CharField(required=False, allow_blank=True)

    def validate(self, attrs):
        action = attrs.get('action')
        comment = (attrs.get('comment') or '').strip()
        if action == 'reject' and not comment:
            raise serializers.ValidationError({'comment': 'Comment is required when rejecting.'})
        attrs['comment'] = comment
        return attrs


class ApprovalActionLogSerializer(serializers.ModelSerializer):
    actor_username = serializers.CharField(source='actor.username', read_only=True)

    class Meta:
        model = ApprovalActionLog
        fields = [
            'id',
            'action',
            'actor',
            'actor_username',
            'comment',
            'previous_status',
            'new_status',
            'created_at',
        ]


ALLOWED_HISTORY_STATUSES = [
    WorkflowStatus.APPROVED,
    WorkflowStatus.CHANGES_REQUESTED,
    WorkflowStatus.PDF_GENERATED,
]
