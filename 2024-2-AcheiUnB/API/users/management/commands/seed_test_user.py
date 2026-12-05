from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from users.models import UserProfile


class Command(BaseCommand):
    help = "Cria ou atualiza a conta de avaliação a partir das variáveis de ambiente."

    def add_arguments(self, parser):
        parser.add_argument(
            "--if-enabled",
            action="store_true",
            help="Executa somente se TEST_USER_LOGIN_ENABLED estiver ativo.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["if_enabled"] and not settings.TEST_USER_LOGIN_ENABLED:
            return

        username = settings.TEST_USER_USERNAME
        email = settings.TEST_USER_EMAIL
        password = settings.TEST_USER_PASSWORD
        if not (username and email and password):
            raise CommandError(
                "Configure TEST_USER_USERNAME, TEST_USER_EMAIL e TEST_USER_PASSWORD."
            )

        User = get_user_model()
        user, created = User.objects.get_or_create(
            username=username, defaults={"email": email, "first_name": "Professor"}
        )
        if (
            user.email.lower() != email
            or user.is_staff
            or user.is_superuser
            or User.objects.filter(email__iexact=email).exclude(pk=user.pk).exists()
        ):
            raise CommandError("O usuário ou e-mail já pertence a outra conta.")

        try:
            user.full_clean(exclude=["password"])
            validate_password(password, user)
        except ValidationError as exc:
            raise CommandError(" ".join(exc.messages)) from exc

        if created or not user.is_active or not user.check_password(password):
            user.is_active = True
            user.set_password(password)
            user.save(update_fields=["is_active", "password"])

        profile, _ = UserProfile.objects.get_or_create(user=user)
        if not profile.welcome_email_sent:
            profile.welcome_email_sent = True
            profile.save(update_fields=["welcome_email_sent"])

        self.stdout.write(self.style.SUCCESS(f"Conta de avaliação pronta: {username}"))
