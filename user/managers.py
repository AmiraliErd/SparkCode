from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from utils.value_objects import PhoneNumber


class UserManager(BaseUserManager):
    def create_user(
            self,
            username,
            phone_number,
            full_name,
            password,
            is_active,
            email=None,
            role_name='user',
    ):
        
        if not username or username == '':
            raise ValueError("نام کاربری اجباری است")

        if not phone_number:
            raise ValueError("شماره تلفن اجباری است")

        validate_phone_number = PhoneNumber(phone_number)

        from django.apps import apps
        role_model = apps.get_model('user', 'Role')
        role = role_model.objects.get_or_create(name=role_name)

        user = self.model(
            username = username,
            phone_number=validate_phone_number.value,
            full_name = full_name,
            is_active=is_active,
            email=email,
            role=role[0],
        )

        user.set_password(password)

        user.save(using=self._db)
        return user

    def create_superuser(self, username, phone_number, password):
        validate_phone_number = PhoneNumber(phone_number)

        from django.apps import apps
        role_model = apps.get_model('user', 'Role')
        role = role_model.objects.get_or_create(name='admin')

        user = self.model(
            username = username,
            phone_number=validate_phone_number.value,
            role=role[0]
        )

        user.set_password(password)

        user.is_active = True
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user
