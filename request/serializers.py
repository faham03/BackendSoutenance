from rest_framework import serializers
from .models import Request


class RequestSerializer(serializers.ModelSerializer):
    requester_name = serializers.CharField(source='requester.get_full_name', read_only=True)
    requester_matricule = serializers.CharField(source='requester.matricule', read_only=True)
    processed_by_name = serializers.CharField(source='processed_by.get_full_name', read_only=True)
    grade_value = serializers.DecimalField(source='grade.value', read_only=True, max_digits=5, decimal_places=2)
    grade_course = serializers.CharField(source='grade.course.title', read_only=True)

    class Meta:
        model = Request
        fields = [
            'id', 'requester', 'requester_name', 'requester_matricule',
            'type_request', 'title', 'description', 'grade', 'grade_value',
            'grade_course', 'status', 'admin_response', 'document',
            'created_at', 'updated_at', 'processed_at', 'processed_by', 'processed_by_name'
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'processed_at',
            'processed_by', 'requester_name', 'requester_matricule'
        ]


class RequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Request
        fields = ['type_request', 'title', 'description', 'grade', 'document']

    def validate(self, data):
        # Validation pour les réclamations de notes
        if data.get('type_request') == 'grade_appeal' and not data.get('grade'):
            raise serializers.ValidationError({
                'grade': "Une réclamation de note doit être associée à une note."
            })

        # Validation du type de demande
        valid_types = ['academic_record', 'certificate', 'grade_appeal', 'administrative', 'other']
        if data.get('type_request') not in valid_types:
            raise serializers.ValidationError({
                'type_request': f"Type de demande invalide. Choisissez parmi: {', '.join(valid_types)}"
            })

        return data

    def create(self, validated_data):
        # Assigner automatiquement l'étudiant connecté
        validated_data['requester'] = self.context['request'].user
        return super().create(validated_data)


class RequestProcessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Request
        fields = ['status', 'admin_response']

    def validate(self, data):
        status = data.get('status')
        admin_response = data.get('admin_response')

        # Pour le traitement, une réponse est requise
        if status in ['approved', 'rejected'] and not admin_response:
            raise serializers.ValidationError({
                'admin_response': "Une réponse est requise pour approuver ou rejeter une demande."
            })

        return data