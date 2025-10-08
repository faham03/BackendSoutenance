from rest_framework import serializers
from .models import User, Notification  # ✅ AJOUTER 'Notification'
from django.contrib.auth.password_validation import validate_password
from courses.models import Filiere, Annee  # ✅ IMPORT AJOUTÉ


class StudentRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    # ✅ NOUVEAUX CHAMPS POUR FILIÈRE/ANNÉE
    filiere = serializers.PrimaryKeyRelatedField(
        queryset=Filiere.objects.all(),
        required=True,
        error_messages={'required': 'Veuillez sélectionner une filière.'}
    )
    annee = serializers.PrimaryKeyRelatedField(
        queryset=Annee.objects.all(),
        required=True,
        error_messages={'required': 'Veuillez sélectionner une année.'}
    )

    class Meta:
        model = User
        fields = (
            'username', 'email', 'password', 'password2',
            'first_name', 'last_name', 'filiere', 'annee'  # ✅ AJOUT
        )

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')

        # ✅ RÉCUPÉRATION FILIÈRE/ANNÉE
        filiere = validated_data.pop('filiere')
        annee = validated_data.pop('annee')

        user = User.objects.create(
            **validated_data,
            role='student',
            filiere=filiere,  # ✅ ASSIGNATION
            annee=annee  # ✅ ASSIGNATION
        )
        user.set_password(password)
        user.save()
        return user


class TeacherRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = (
            'username', 'email', 'password', 'password2',
            'first_name', 'last_name'
        )

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')

        user = User.objects.create(
            **validated_data,
            role='teacher'
        )
        user.set_password(password)
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'matricule', 'photo_profile', 'date_joined'
        )
        read_only_fields = ('id', 'date_joined', 'matricule', 'role')


from rest_framework import serializers
from .models import User, Notification  # ✅ AJOUTER 'Notification'
from django.contrib.auth.password_validation import validate_password
from courses.models import Filiere, Annee  # ✅ IMPORT AJOUTÉ


class StudentRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    # ✅ NOUVEAUX CHAMPS POUR FILIÈRE/ANNÉE
    filiere = serializers.PrimaryKeyRelatedField(
        queryset=Filiere.objects.all(),
        required=True,
        error_messages={'required': 'Veuillez sélectionner une filière.'}
    )
    annee = serializers.PrimaryKeyRelatedField(
        queryset=Annee.objects.all(),
        required=True,
        error_messages={'required': 'Veuillez sélectionner une année.'}
    )

    class Meta:
        model = User
        fields = (
            'username', 'email', 'password', 'password2',
            'first_name', 'last_name', 'filiere', 'annee'  # ✅ AJOUT
        )

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')

        # ✅ RÉCUPÉRATION FILIÈRE/ANNÉE
        filiere = validated_data.pop('filiere')
        annee = validated_data.pop('annee')

        user = User.objects.create(
            **validated_data,
            role='student',
            filiere=filiere,  # ✅ ASSIGNATION
            annee=annee  # ✅ ASSIGNATION
        )
        user.set_password(password)
        user.save()
        return user


class TeacherRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password2 = serializers.CharField(write_only=True, required=True)

    class Meta:
        model = User
        fields = (
            'username', 'email', 'password', 'password2',
            'first_name', 'last_name'
        )

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError({"password": "Les mots de passe ne correspondent pas."})
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')

        user = User.objects.create(
            **validated_data,
            role='teacher'
        )
        user.set_password(password)
        user.save()
        return user


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name',
            'role', 'matricule', 'photo_profile', 'date_joined'
        )
        read_only_fields = ('id', 'date_joined', 'matricule', 'role')


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer pour la mise à jour du profil"""

    class Meta:
        model = User
        fields = (
            'id', 'username', 'email', 'first_name', 'last_name',
            'photo_profile', 'contact_urgence',
            'role'
        )
        read_only_fields = ('id', 'username', 'is_student', 'is_teacher', 'is_admin')


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password2 = serializers.CharField(required=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password2']:
            raise serializers.ValidationError({"new_password": "Les mots de passe ne correspondent pas."})
        return attrs


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'id', 'title', 'message', 'notification_type',
            'is_read', 'related_object_id', 'related_content_type',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password2 = serializers.CharField(required=True)

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password2']:
            raise serializers.ValidationError({"new_password": "Les mots de passe ne correspondent pas."})
        return attrs


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = [
            'id', 'title', 'message', 'notification_type',
            'is_read', 'related_object_id', 'related_content_type',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']