from rest_framework import serializers
from .models import Contact, Cooperation


class ContactSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contact
        fields = "__all__"

    def validate(self, attrs):
        request = self.context.get("request")
        is_admin = request and request.user and request.user.is_staff

        if not is_admin and "answer" in attrs:
            raise serializers.ValidationError({"answer": "شما اجازه وارد کردن پاسخ را ندارید."})

        return attrs
    

class CooperationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cooperation
        fields = "__all__"

    def validate_file(self, value):
        if value.content_type != "application/pdf":
            raise serializers.ValidationError("فقط فایل‌های PDF مجاز هستند.")
        if not value.name.endswith(".pdf"):
            raise serializers.ValidationError("پسوند فایل باید .pdf باشد.")
        return value

    def validate(self, attrs):
        request = self.context.get("request")
        is_admin = request and request.user and request.user.is_staff

        if not is_admin and "answer" in attrs and attrs.get("answer"):
            raise serializers.ValidationError({"answer": "شما اجازه وارد کردن پاسخ را ندارید."})
        
        return attrs
