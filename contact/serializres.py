from rest_framework import serializers
from .models import Contact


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
