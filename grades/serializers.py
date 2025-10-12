from rest_framework import serializers
from .models import Grade, GradeClaim


class GradeSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    student_matricule = serializers.CharField(source='student.matricule', read_only=True)
    course_code = serializers.CharField(source='course.code', read_only=True)
    course_title = serializers.CharField(source='course.title', read_only=True)
    created_by_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Grade
        fields = [
            'id', 'student', 'student_name', 'student_matricule', 'course', 'course_code',
            'course_title', 'value', 'weight', 'evaluation_type', 'comment',
            'evaluation_date', 'semester', 'created_by', 'created_by_name',
            'created_at', 'status', 'status_display'
        ]
        read_only_fields = ['id', 'created_at']


class GradeCreateSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(
        choices=['pending', 'validated'],
        default='validated',
        required=False,
        help_text="Par défaut, la note est validée automatiquement"
    )

    class Meta:
        model = Grade
        fields = [
            'student', 'course', 'value', 'weight', 'evaluation_type',
            'comment', 'evaluation_date', 'semester', 'status'
        ]

    def validate(self, data):
        # Validation de la note entre 0 et 20
        value = data.get('value')
        if value and (value < 0 or value > 20):
            raise serializers.ValidationError({
                'value': 'La note doit être comprise entre 0 et 20.'
            })

        # Validation du poids
        weight = data.get('weight')
        if weight and (weight < 0.1 or weight > 5.0):
            raise serializers.ValidationError({
                'weight': 'Le coefficient doit être compris entre 0.1 et 5.0.'
            })

        return data

    def create(self, validated_data):
        # Assigner automatiquement l'enseignant connecté
        validated_data['created_by'] = self.context['request'].user

        # Si pas de status spécifié, valider automatiquement
        if 'status' not in validated_data:
            validated_data['status'] = 'validated'

        return super().create(validated_data)


class GradeClaimSerializer(serializers.ModelSerializer):
    student_name = serializers.CharField(source='student.get_full_name', read_only=True)
    course_code = serializers.CharField(source='grade.course.code', read_only=True)
    course_title = serializers.CharField(source='grade.course.title', read_only=True)
    grade_value = serializers.DecimalField(source='grade.value', read_only=True, max_digits=5, decimal_places=2)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = GradeClaim
        fields = [
            'id', 'grade', 'student', 'student_name', 'course_code', 'course_title',
            'grade_value', 'reason', 'created_at', 'status', 'status_display',
            'admin_response', 'responded_at', 'responded_by'
        ]
        read_only_fields = ['id', 'created_at', 'responded_at', 'responded_by']


class GradeClaimCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = GradeClaim
        fields = ['grade', 'reason']

    def validate(self, data):
        # Vérifier que l'étudiant est bien le propriétaire de la note
        grade = data.get('grade')
        request = self.context['request']

        if grade and grade.student != request.user:
            raise serializers.ValidationError({
                'grade': "Vous ne pouvez réclamer que vos propres notes."
            })

        return data

    def create(self, validated_data):
        # Assigner automatiquement l'étudiant connecté
        validated_data['student'] = self.context['request'].user
        return super().create(validated_data)