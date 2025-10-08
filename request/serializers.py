from rest_framework import serializers
from .models import Request


class RequestSerializer(serializers.ModelSerializer):
    requester_name = serializers.CharField(source='requester.get_full_name', read_only=True)
    requester_matricule = serializers.CharField(source='requester.matricule', read_only=True)
    processed_by_name = serializers.CharField(source='processed_by.get_full_name', read_only=True)
    grade_value = serializers.DecimalField(source='grade.value', read_only=True, max_digits=5, decimal_places=2)
    grade_course = serializers.CharField(source='grade.course.title', read_only=True)
    # ✅ AJOUT: URL du document admin
    admin_document_url = serializers.FileField(source='admin_document', read_only=True)
    has_admin_document = serializers.BooleanField(read_only=True)

    class Meta:
        model = Request
        fields = [
            'id', 'requester', 'requester_name', 'requester_matricule',
            'type_request', 'title', 'description', 'grade', 'grade_value',
            'grade_course', 'status', 'admin_response', 'document',
            'admin_document', 'admin_document_url', 'has_admin_document',  # ✅ AJOUT
            'created_at', 'updated_at', 'processed_at', 'processed_by', 'processed_by_name'
        ]
        read_only_fields = [
            'id', 'created_at', 'updated_at', 'processed_at',
            'processed_by', 'requester_name', 'requester_matricule', 'has_admin_document'
        ]

class RequestCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Request
        fields = ['type_request', 'title', 'description', 'grade', 'document']

    def validate(self, data):
        if data.get('type_request') == 'grade_appeal' and not data.get('grade'):
            raise serializers.ValidationError({
                'grade': "Une réclamation de note doit être associée à une note."
            })

        valid_types = ['academic_record', 'certificate', 'grade_appeal', 'administrative', 'other']
        if data.get('type_request') not in valid_types:
            raise serializers.ValidationError({
                'type_request': f"Type de demande invalide. Choisissez parmi: {', '.join(valid_types)}"
            })

        return data

    def create(self, validated_data):
        validated_data['requester'] = self.context['request'].user
        return super().create(validated_data)

class RequestProcessSerializer(serializers.ModelSerializer):
    # ✅ AJOUT: Champ pour upload de document
    admin_document = serializers.FileField(required=False, allow_null=True)

    class Meta:
        model = Request
        fields = ['status', 'admin_response', 'admin_document']  # ✅ AJOUT admin_document

    def validate(self, data):
        status = data.get('status')
        admin_response = data.get('admin_response')

        if status in ['approved', 'rejected'] and not admin_response:
            raise serializers.ValidationError({
                'admin_response': "Une réponse est requise pour approuver ou rejeter une demande."
            })

        return data