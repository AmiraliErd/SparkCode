from django.shortcuts import render, get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Contact
from .serializres import ContactSerializer
from rest_framework.permissions import IsAuthenticated,AllowAny, IsAdminUser


class ContactSendView(APIView):
    permission_classes = [AllowAny]
    serializer_class = ContactSerializer

    def post(self, request):
        serializer = ContactSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response({"message": "پیام شما با موفقیت ارسال شد."}, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    

class ContactListView(APIView):
    permission_classes = [IsAdminUser]
    serializer_class = ContactSerializer

    def get(self, request):
        contacts = Contact.objects.all().order_by('-id')
        serializer = ContactSerializer(contacts, many=True)

        return Response(serializer, status=status.HTTP_200_OK)
    

class ContactReplyView(APIView):
    permission_classes = [IsAdminUser]
    serializer_class = ContactSerializer

    def put(self, request, pk):
        try:
            contact = Contact.objects.get(id=pk)
        except Contact.DoesNotExist:
            return Response({"error": "پیامی با این شناسه پیدا نشد."}, status=status.HTTP_404_NOT_FOUND)

        answer = request.data.get("answer")
        if not answer:
            return Response({"error": "لطفا پاسخ خود را وارد کنید"}, status=status.HTTP_400_BAD_REQUEST)
 
        contact.answer = answer
        contact.save()
        return Response({"message": "پاسخ ثبت شد."}, status=status.HTTP_200_OK)
