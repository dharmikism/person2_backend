from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import (
	ApprovalActionLog,
	CourseSubmission,
	FacultyCourseAssignment,
	WorkflowStatus,
)
from .permissions import IsHOD
from .serializers import (
	ALLOWED_HISTORY_STATUSES,
	ApprovalActionLogSerializer,
	AssignmentCreateSerializer,
	AssignmentListSerializer,
	CourseSubmissionListSerializer,
	HODDecisionSerializer,
)


class HODAssignmentListView(APIView):
	permission_classes = [IsHOD]

	def get(self, request):
		queryset = FacultyCourseAssignment.objects.select_related('course', 'faculty').filter(is_active=True)
		serializer = AssignmentListSerializer(queryset, many=True)
		return Response(serializer.data, status=status.HTTP_200_OK)


class HODAssignmentCreateView(APIView):
	permission_classes = [IsHOD]

	@transaction.atomic
	def post(self, request):
		serializer = AssignmentCreateSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		course_id = serializer.validated_data['course_id']
		faculty_id = serializer.validated_data['faculty_id']

		existing_active = (
			FacultyCourseAssignment.objects.select_related('faculty', 'course')
			.filter(course_id=course_id, is_active=True)
			.first()
		)

		if existing_active and existing_active.faculty_id == faculty_id:
			return Response(
				{'detail': 'Course is already assigned to the selected faculty.'},
				status=status.HTTP_200_OK,
			)

		if existing_active:
			existing_active.is_active = False
			existing_active.save(update_fields=['is_active', 'updated_at'])

		assignment = FacultyCourseAssignment.objects.create(
			course_id=course_id,
			faculty_id=faculty_id,
			assigned_by=request.user,
			is_active=True,
		)

		CourseSubmission.objects.create(
			assignment=assignment,
			submitted_by=assignment.faculty,
			status=WorkflowStatus.ASSIGNED,
		)

		ApprovalActionLog.objects.create(
			assignment=assignment,
			action=(
				ApprovalActionLog.ACTION_REASSIGN if existing_active else ApprovalActionLog.ACTION_ASSIGN
			),
			actor=request.user,
			comment=(
				f'Reassigned from faculty ID {existing_active.faculty_id} to {faculty_id}'
				if existing_active
				else 'Initial assignment'
			),
			previous_status='',
			new_status=WorkflowStatus.ASSIGNED,
		)

		response_serializer = AssignmentListSerializer(assignment)
		return Response(response_serializer.data, status=status.HTTP_201_CREATED)


class HODSubmittedQueueView(APIView):
	permission_classes = [IsHOD]

	def get(self, request):
		queryset = (
			CourseSubmission.objects.select_related('assignment__course', 'assignment__faculty')
			.filter(status=WorkflowStatus.SUBMITTED, assignment__is_active=True)
			.order_by('-submitted_at', '-updated_at')
		)
		serializer = CourseSubmissionListSerializer(queryset, many=True)
		return Response(serializer.data, status=status.HTTP_200_OK)


class HODReviewPendingView(APIView):
	permission_classes = [IsHOD]

	def get(self, request):
		queryset = (
			CourseSubmission.objects.select_related('assignment__course', 'assignment__faculty')
			.filter(
				status__in=[
					WorkflowStatus.ASSIGNED,
					WorkflowStatus.IN_PROGRESS,
					WorkflowStatus.SUBMITTED,
				],
				assignment__is_active=True,
			)
			.order_by('-updated_at')
		)
		serializer = CourseSubmissionListSerializer(queryset, many=True)
		return Response(serializer.data, status=status.HTTP_200_OK)


class HODReviewHistoryView(APIView):
	permission_classes = [IsHOD]

	def get(self, request):
		queryset = (
			CourseSubmission.objects.select_related('assignment__course', 'assignment__faculty')
			.filter(status__in=ALLOWED_HISTORY_STATUSES)
			.order_by('-reviewed_at', '-updated_at')
		)
		serializer = CourseSubmissionListSerializer(queryset, many=True)
		return Response(serializer.data, status=status.HTTP_200_OK)


class HODDecisionView(APIView):
	permission_classes = [IsHOD]

	@transaction.atomic
	def post(self, request, submission_id):
		serializer = HODDecisionSerializer(data=request.data)
		serializer.is_valid(raise_exception=True)
		decision = serializer.validated_data['action']
		comment = serializer.validated_data['comment']

		try:
			submission = CourseSubmission.objects.select_related('assignment__course').get(id=submission_id)
		except CourseSubmission.DoesNotExist:
			return Response({'detail': 'Submission not found.'}, status=status.HTTP_404_NOT_FOUND)

		if submission.status != WorkflowStatus.SUBMITTED:
			return Response(
				{'detail': 'Only submitted items can be approved or rejected.'},
				status=status.HTTP_400_BAD_REQUEST,
			)

		previous_status = submission.status
		if decision == 'approve':
			submission.status = WorkflowStatus.APPROVED
			submission.rejection_comment = ''
			action = ApprovalActionLog.ACTION_APPROVE
		else:
			submission.status = WorkflowStatus.CHANGES_REQUESTED
			submission.rejection_comment = comment
			action = ApprovalActionLog.ACTION_REJECT

		submission.reviewed_by = request.user
		submission.reviewed_at = timezone.now()
		submission.save(
			update_fields=[
				'status',
				'rejection_comment',
				'reviewed_by',
				'reviewed_at',
				'updated_at',
			]
		)

		ApprovalActionLog.objects.create(
			submission=submission,
			assignment=submission.assignment,
			action=action,
			actor=request.user,
			comment=comment,
			previous_status=previous_status,
			new_status=submission.status,
		)

		return Response(
			{
				'submission_id': submission.id,
				'status': submission.status,
				'rejection_comment': submission.rejection_comment,
			},
			status=status.HTTP_200_OK,
		)


class HODSubmissionLogsView(APIView):
	permission_classes = [IsHOD]

	def get(self, request, submission_id):
		if not CourseSubmission.objects.filter(id=submission_id).exists():
			return Response({'detail': 'Submission not found.'}, status=status.HTTP_404_NOT_FOUND)

		logs = ApprovalActionLog.objects.select_related('actor').filter(submission_id=submission_id)
		serializer = ApprovalActionLogSerializer(logs, many=True)
		return Response(serializer.data, status=status.HTTP_200_OK)


class HODDashboardSummaryView(APIView):
	permission_classes = [IsHOD]

	def get(self, request):
		active_assignments = FacultyCourseAssignment.objects.filter(is_active=True).count()
		submitted_count = CourseSubmission.objects.filter(status=WorkflowStatus.SUBMITTED).count()
		pending_count = CourseSubmission.objects.filter(
			status__in=[WorkflowStatus.ASSIGNED, WorkflowStatus.IN_PROGRESS, WorkflowStatus.SUBMITTED]
		).count()
		approved_count = CourseSubmission.objects.filter(status=WorkflowStatus.APPROVED).count()
		changes_requested_count = CourseSubmission.objects.filter(
			status=WorkflowStatus.CHANGES_REQUESTED
		).count()
		pdf_generated_count = CourseSubmission.objects.filter(status=WorkflowStatus.PDF_GENERATED).count()

		return Response(
			{
				'active_assignments': active_assignments,
				'submitted_for_review': submitted_count,
				'pending_items': pending_count,
				'approved': approved_count,
				'changes_requested': changes_requested_count,
				'pdf_generated': pdf_generated_count,
			},
			status=status.HTTP_200_OK,
		)
