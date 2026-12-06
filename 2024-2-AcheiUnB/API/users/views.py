import logging
from datetime import datetime
from hashlib import sha256

import cloudinary
import cloudinary.uploader
import requests
from django.conf import settings
from django.contrib.auth import authenticate, get_user_model, login
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_safe
from django_filters.rest_framework import DjangoFilterBackend
from drf_yasg import openapi
from drf_yasg.utils import swagger_auto_schema
from msal import ConfidentialClientApplication
from rest_framework import status
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import IsAdminUser, IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.tokens import RefreshToken

from .campus_graph import get_campus_graph, serialize_campus_options
from .filters import ItemFilter
from .models import Brand, Category, Color, Item, ItemImage, Location, UserProfile
from .serializers import (
    BrandSerializer,
    CategorySerializer,
    ColorSerializer,
    ItemImageSerializer,
    ItemSerializer,
    LocationSerializer,
)
from .tasks import find_and_notify_matches_task, upload_images_to_cloudinary


class UserListView(View):
    """
    Endpoint para listar todos os usuários e obter um usuário pelo ID.
    """

    @swagger_auto_schema(
        operation_description="Retorna um usuário pelo ID",
        responses={
            200: openapi.Response(
                "Usuário encontrado",
                openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "id": openapi.Schema(
                            type=openapi.TYPE_INTEGER, description="ID do usuário"
                        ),
                        "first_name": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Nome do usuário"
                        ),
                        "email": openapi.Schema(
                            type=openapi.TYPE_STRING, description="E-mail do usuário"
                        ),
                        "foto": openapi.Schema(
                            type=openapi.TYPE_STRING, description="URL da foto do usuário"
                        ),
                    },
                ),
            )
        },
    )
    def get(self, request, user_id=None):
        if user_id:
            user = get_object_or_404(User, id=user_id)
            profile = getattr(user, "profile", None)
            profile_picture = profile.profile_picture if profile else None

            first_name = user.first_name
            last_name = user.last_name
            if not first_name and last_name:
                first_name = last_name
                last_name = ""

            user_data = {
                "id": user.id,
                "first_name": first_name or user.username,
                "last_name": last_name,
                "email": user.email,
                "foto": profile_picture,
            }
            return JsonResponse(user_data, status=200)

        users = User.objects.all()
        users_data = [
            {
                "id": user.id,
                "first_name": user.first_name
                or (user.last_name if not user.first_name else "")
                or user.username,
                "last_name": "" if not user.first_name and user.last_name else user.last_name,
                "email": user.email,
                "foto": getattr(user.profile, "profile_picture", None),
            }
            for user in users
        ]

        return JsonResponse(users_data, safe=False, status=200)


MICROSOFT_SCOPES = ["User.Read", "email"]
logger = logging.getLogger(__name__)
User = get_user_model()


class FoundItemPagination(PageNumberPagination):
    """Paginação personalizada para itens achados."""

    page_size = 27


class LostItemPagination(PageNumberPagination):
    """Paginação personalizada para itens perdidos."""

    page_size = 27


class ItemViewSet(ModelViewSet):
    serializer_class = ItemSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ItemFilter
    search_fields = ["name", "description", "category__name", "location__name"]

    ordering_fields = ["created_at", "found_lost_date"]

    @swagger_auto_schema(
        operation_description="Retorna a lista de itens cadastrados no sistema.",
        responses={200: openapi.Response("Lista de itens", ItemSerializer(many=True))},
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        operation_description="Cria um novo item.",
        request_body=ItemSerializer,
        responses={201: openapi.Response("Item criado com sucesso", ItemSerializer)},
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    def get_queryset(self):

        self.request.query_params.get("status", None)
        if "found" in self.request.path:
            return (
                Item.objects.filter(status="found")
                .select_related("category", "location", "color", "brand")
                .prefetch_related("images")
                .order_by("-created_at")
            )
        elif "lost" in self.request.path:
            return (
                Item.objects.filter(status="lost")
                .select_related("category", "location", "color", "brand")
                .prefetch_related("images")
                .order_by("-created_at")
            )

        return (
            Item.objects.select_related("category", "location", "color", "brand")
            .prefetch_related("images")
            .order_by("-created_at")
        )

    def get_paginated_response(self, data):
        total_found = Item.objects.filter(status="found").count()
        total_lost = Item.objects.filter(status="lost").count()
        paginated_response = super().get_paginated_response(data)
        paginated_response.data.update(
            {
                "total_found": total_found,
                "total_lost": total_lost,
            }
        )
        return paginated_response

    def schedule_match_task(self, item):
        find_and_notify_matches_task.apply_async((item.id,), countdown=10)

    def perform_create(self, serializer):
        item = serializer.save(
            user=self.request.user if self.request.user.is_authenticated else None
        )
        self.schedule_match_task(item)

    def perform_update(self, serializer):
        item = serializer.save(
            user=self.request.user if self.request.user.is_authenticated else None
        )
        self.schedule_match_task(item)


class CampusGraphView(APIView):
    """Expõe o grafo do campus e os vértices alcançáveis a partir de uma coordenada."""

    permission_classes = [IsAuthenticatedOrReadOnly]

    def get(self, request):
        params = request.query_params
        graph = get_campus_graph(params.get("campus", "darcy"))
        if graph is None:
            return Response(
                {"detail": "O mapa e o grafo estão disponíveis apenas para 'darcy'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        latitude = params.get("latitude")
        longitude = params.get("longitude")
        if (latitude is None) != (longitude is None):
            return Response(
                {"detail": "Latitude e longitude devem ser informadas juntas."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            max_depth = int(params.get("max_depth", 2))
            if not 0 <= max_depth <= 4:
                raise ValueError
            if latitude is not None:
                latitude, longitude = float(latitude), float(longitude)
        except ValueError:
            return Response(
                {"detail": "Informe coordenadas numéricas e uma profundidade entre 0 e 4."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        graph_data = graph.serialize(include_edges=settings.CAMPUS_GRAPH_SHOW_EDGES)
        graph_data["campuses"] = serialize_campus_options()
        if latitude is not None:
            if not graph.contains_coordinates(latitude, longitude):
                return Response(
                    {"detail": "As coordenadas estão fora do campus selecionado."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            nearest_node = graph.nearest_node(latitude, longitude)
            graph_data.update(
                nearest_node=nearest_node,
                nearby_nodes=graph.nearby_nodes(nearest_node, max_depth=max_depth),
                max_depth=max_depth,
            )
        return Response(graph_data)


""" Estrutura de match para implementação futura
Match de itens caso o usuário queira ver os possíveis matches pelo site:

 class MatchItemViewSet(APIView):
     permission_classes = [IsAuthenticated]

     def get(self, request, item_id):
          retorna possiveis matches
         try:
             target_item = Item.objects.get(id=item_id, user=request.user)
         except Item.DoesNotExist:
             return Response({"error": "Item não encontrado."}, status=404)

         matches = find_and_notify_matches(target_item)
         data = [
             {
                 "id": match.id,
                 "barcode": match.barcode,
                 "status": match.status,
                 "name": match.name,
                 "description": match.description,
             }
             for match in matches
         ]
         return Response(data, status=200)"""


class MyItemsLostView(APIView):
    """
    listar os itens do usuário dividos em 'lost' e 'found'.
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_description="Retorna a lista de itens perdidos pelo usuário autenticado.",
        responses={
            200: openapi.Response("Lista de itens perdidos", ItemSerializer(many=True))
        },
    )
    def get(self, request):
        user = request.user

        lost_items = Item.objects.filter(user=user, status="lost")

        serializer = ItemSerializer(lost_items, many=True)

        return Response(serializer.data)


class MyItemsFoundView(APIView):
    """
    listar os itens do usuário 'found'
    """

    @swagger_auto_schema(
        operation_description="Retorna a lista de itens achados pelo usuário autenticado.",
        responses={200: openapi.Response("Lista de itens achados", ItemSerializer(many=True))},
    )
    def get(self, request):
        user = request.user
        found_items = Item.objects.filter(user=user, status="found")
        serializer = ItemSerializer(found_items, many=True)
        return Response(serializer.data)


class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = None


class LocationViewSet(ModelViewSet):
    queryset = Location.objects.all()
    serializer_class = LocationSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = None


class ColorViewSet(ModelViewSet):
    queryset = Color.objects.all()
    serializer_class = ColorSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    pagination_class = None


class BrandViewSet(ModelViewSet):
    queryset = Brand.objects.all()
    serializer_class = BrandSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = None


class ItemImageViewSet(ModelViewSet):
    serializer_class = ItemImageSerializer

    def get_queryset(self):
        item_id = self.kwargs.get("item_id")
        return ItemImage.objects.filter(item_id=item_id)

    def create(self, request, *args, **kwargs):
        item_id = self.kwargs.get("item_id")
        try:
            item = Item.objects.get(id=item_id)
        except Item.DoesNotExist:
            return Response({"error": "Item not found"}, status=status.HTTP_404_NOT_FOUND)

        MAX_IMAGES = 2

        if item.images.count() >= MAX_IMAGES:
            return Response(
                {"error": f"Você pode adicionar no máximo {MAX_IMAGES} imagens por item."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        image_file = request.FILES.get("image")

        if not image_file:
            return Response({"error": "No image provided"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            upload_result = cloudinary.uploader.upload(image_file)
            image_url = upload_result.get("secure_url")
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        serializer = self.get_serializer(data={"image_url": image_url})
        serializer.is_valid(raise_exception=True)
        serializer.save(item=item)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class UserValidateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"message": "Token válido"})


class UserDetailView(APIView):
    """
    Retorna os detalhes do usuário autenticado.
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_description="Retorna os detalhes do usuário autenticado.",
        responses={
            200: openapi.Response(
                "Detalhes do usuário",
                openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "id": openapi.Schema(
                            type=openapi.TYPE_INTEGER, description="ID do usuário"
                        ),
                        "username": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Nome de usuário"
                        ),
                        "email": openapi.Schema(
                            type=openapi.TYPE_STRING, description="E-mail do usuário"
                        ),
                        "first_name": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Primeiro nome"
                        ),
                        "last_name": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Último nome"
                        ),
                        "matricula": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Matrícula (se aluno UnB)"
                        ),
                        "foto": openapi.Schema(
                            type=openapi.TYPE_STRING, description="URL da foto do usuário"
                        ),
                    },
                ),
            )
        },
    )
    def get(self, request):
        user = request.user
        request.headers.get("Authorization", "").replace("Bearer ", "")
        logger.info(f"Usuário autenticado: {user.username} (ID: {user.id})")

        try:
            profile = UserProfile.objects.get(user=user)
            foto_url = profile.profile_picture
        except UserProfile.DoesNotExist:
            foto_url = None

        matricula = user.email.split("@")[0] if "@aluno.unb.br" in user.email else None

        # Se não tem first_name e usa last_name como substituto, então limpa last_name
        first_name = user.first_name
        last_name = user.last_name
        if not first_name and last_name:
            first_name = last_name
            last_name = ""

        user_data = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "first_name": first_name or user.username,
            "last_name": last_name,
            "matricula": matricula,
            "foto": foto_url,
        }
        return Response(user_data)


def fetch_user_data(access_token):
    response = requests.get(
        "https://graph.microsoft.com/v1.0/me",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()


def save_or_update_user(user_data, access_token=None):
    email = (user_data.get("userPrincipalName") or "").strip().lower()
    if "@" not in email or len(email) > User._meta.get_field("email").max_length:
        raise ValueError("A Microsoft não retornou um identificador de usuário válido.")

    if email == settings.TEST_USER_EMAIL.lower():
        raise PermissionDenied("Conta reservada para o acesso de avaliação.")

    # O nome completo evita colisões entre contas com o mesmo prefixo em domínios distintos.
    username = email
    if len(username) > User._meta.get_field("username").max_length:
        username = f"microsoft-{sha256(email.encode()).hexdigest()}"

    user = User.objects.filter(email__iexact=email).first()
    created = False
    if user is None:
        user, created = User.objects.get_or_create(username=username, defaults={"email": email})
    if (
        user.email.lower() != email
        or not user.is_active
        or user.is_staff
        or user.is_superuser
        or getattr(getattr(user, "profile", None), "is_banned", False)
        or (user.has_usable_password() and user.password not in ("", "defaultpassword"))
    ):
        raise PermissionDenied("Esta conta não está disponível para login Microsoft.")

    if user.has_usable_password():
        user.set_unusable_password()
    user.first_name = user_data.get("givenName") or ""
    user.last_name = user_data.get("surname") or ""
    user.save(update_fields=["password", "first_name", "last_name"])

    if access_token:
        try:
            photo_blob = get_user_photo(access_token)
            if photo_blob:
                upload_images_to_cloudinary.delay(user.profile.id, [photo_blob], object_type="user")
        except Exception:
            logger.info("Não foi possível atualizar a foto Microsoft do usuário.", exc_info=True)
    return user, created


def _microsoft_client():
    return ConfidentialClientApplication(
        client_id=settings.MICROSOFT_CLIENT_ID,
        client_credential=settings.MICROSOFT_CLIENT_SECRET,
        authority=settings.MICROSOFT_AUTHORITY,
    )


def _login_response(request, user):
    login(request, user)
    response = HttpResponseRedirect(f"{settings.FRONTEND_URL.rstrip('/')}/#/found")
    response.set_cookie(
        "access_token",
        str(RefreshToken.for_user(user).access_token),
        httponly=True,
        secure=request.is_secure(),
        samesite="Lax",
        max_age=3600,
    )
    return response


@require_safe
def microsoft_login(request):
    if not (settings.MICROSOFT_CLIENT_ID and settings.MICROSOFT_CLIENT_SECRET):
        return JsonResponse({"error": "Login Microsoft ainda não configurado."}, status=503)

    try:
        flow = _microsoft_client().initiate_auth_code_flow(
            scopes=MICROSOFT_SCOPES, redirect_uri=settings.MICROSOFT_REDIRECT_URI
        )
        auth_uri = flow["auth_uri"]
    except (KeyError, ValueError, requests.RequestException):
        logger.exception("Falha ao iniciar login Microsoft.")
        return JsonResponse({"error": "Não foi possível iniciar o login Microsoft."}, status=502)

    request.session["microsoft_auth_flow"] = flow
    return redirect(auth_uri)


@require_safe
def microsoft_callback(request):
    if not request.GET.get("code"):
        return JsonResponse({"error": "Código de autorização não fornecido."}, status=400)

    flow = request.session.pop("microsoft_auth_flow", None)
    if not flow or request.GET.get("state") != flow.get("state"):
        return JsonResponse({"error": "Sessão de login inválida ou expirada."}, status=400)

    try:
        token_response = _microsoft_client().acquire_token_by_auth_code_flow(
            flow, request.GET.dict()
        )
        access_token = token_response.get("access_token")
        if not access_token:
            return JsonResponse({"error": "Falha ao adquirir token de acesso."}, status=400)

        user, _ = save_or_update_user(fetch_user_data(access_token), access_token)
        return _login_response(request, user)
    except PermissionDenied:
        return JsonResponse({"error": "Conta indisponível."}, status=403)
    except ValueError:
        return JsonResponse({"error": "Resposta de autenticação inválida."}, status=400)
    except requests.RequestException:
        logger.exception("Não foi possível concluir o login Microsoft.")
        return JsonResponse({"error": "Não foi possível concluir o login Microsoft."}, status=502)


@never_cache
@require_http_methods(["GET", "POST"])
def test_user_login(request):
    if not settings.TEST_USER_LOGIN_ENABLED:
        raise Http404

    if request.method == "GET":
        return render(request, "users/login.html")

    username = request.POST.get("username", "").strip()
    user = authenticate(request, username=username, password=request.POST.get("password", ""))
    if (
        user
        and username == settings.TEST_USER_USERNAME
        and user.email.lower() == settings.TEST_USER_EMAIL.lower()
        and not (user.is_staff or user.is_superuser)
        and not getattr(getattr(user, "profile", None), "is_banned", False)
    ):
        return _login_response(request, user)

    return render(
        request, "users/login.html", {"error": "Usuário ou senha inválidos."}, status=401
    )


def get_user_data(access_token):
    """Busca os dados do usuário autenticado na Microsoft Graph API."""
    url = "https://graph.microsoft.com/v1.0/me"
    headers = {"Authorization": f"Bearer {access_token}"}
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(
            f"Erro ao buscar dados do usuário: {response.status_code} - {response.text}"
        )


class TestUserView(APIView):
    """
    View para testar criação e recuperação de usuários.
    """

    permission_classes = [IsAdminUser]

    def post(self, request):
        """
        Testa a criação de um usuário completo no banco de dados.
        """
        if not request.user.is_superuser:
            raise PermissionDenied

        data = request.data

        try:
            user, created = User.objects.update_or_create(
                email=data.get("email"),
                defaults={
                    "username": data.get("username"),
                    "first_name": data.get("first_name"),
                    "last_name": data.get("last_name"),
                    "password": data.get("password", ""),
                    "last_login": data.get("last_login", datetime.now()),
                    "is_superuser": data.get("is_superuser", False),
                    "is_staff": data.get("is_staff", False),
                    "is_active": data.get("is_active", True),
                    "date_joined": data.get("date_joined", datetime.now()),
                },
            )
            return Response(
                {
                    "message": "Usuário criado/atualizado",
                    "user_id": user.id,
                },
                status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def get(self, request):
        """
        Testa a recuperação de todos os usuários do banco de dados.
        """
        users = User.objects.all().values(
            "id",
            "email",
            "username",
            "first_name",
            "last_name",
            "last_login",
            "is_superuser",
            "is_staff",
            "is_active",
            "date_joined",
        )
        return Response(list(users), status=status.HTTP_200_OK)


def get_user_photo(access_token):
    """
    Busca o blob da foto do usuário autenticado na Microsoft Graph API.

    :param access_token: O token de acesso do usuário.
    :return: O conteúdo da foto do usuário (blob).
    """
    url = "https://graph.microsoft.com/v1.0/me/photo/$value"
    headers = {"Authorization": f"Bearer {access_token}"}

    response = requests.get(url, headers=headers, timeout=10)
    if response.status_code == 200:
        return response.content
    else:
        raise Exception(
            f"Erro ao buscar a foto do usuário: {response.status_code} - {response.text}"
        )


class DeleteUserView(View):
    """
    Endpoint para deletar usuários pelo ID.
    """

    def delete(self, request, user_id):
        if not request.user.is_superuser:
            raise PermissionDenied
        try:
            user = User.objects.get(id=user_id)
            user.delete()
            return JsonResponse(
                {"message": f"Usuário com ID {user_id} foi deletado com sucesso."},
                status=200,
            )
        except User.DoesNotExist:
            return JsonResponse({"error": "Usuário não encontrado."}, status=404)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    @method_decorator(csrf_exempt)
    def post(self, request):
        response = JsonResponse({"detail": "Logout realizado com sucesso."})
        response.delete_cookie("access_token")
        response.delete_cookie("refresh_token")
        if hasattr(request, "session"):
            request.session.flush()
        return response


class UserProfileView(APIView):
    """
    Endpoint para visualizar o perfil público de um usuário.
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_description="Retorna as informações do perfil público de um usuário",
        responses={
            200: openapi.Response(
                "Perfil público do usuário",
                openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "id": openapi.Schema(
                            type=openapi.TYPE_INTEGER, description="ID do usuário"
                        ),
                        "username": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Nome de usuário"
                        ),
                        "first_name": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Nome"
                        ),
                        "last_name": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Sobrenome"
                        ),
                        "email": openapi.Schema(type=openapi.TYPE_STRING, description="Email"),
                        "matricula": openapi.Schema(
                            type=openapi.TYPE_STRING, description="Matrícula"
                        ),
                        "foto": openapi.Schema(
                            type=openapi.TYPE_STRING, description="URL da foto de perfil"
                        ),
                        "is_active": openapi.Schema(
                            type=openapi.TYPE_BOOLEAN, description="Status do usuário"
                        ),
                    },
                ),
            ),
            404: "Usuário não encontrado",
        },
    )
    def get(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)
            profile = getattr(user, "profile", None)

            # Verifica se o usuário solicitado está banido, caso afirmativo
            # retorna informações limitadas
            is_banned = profile.is_banned if profile else False
            if is_banned and request.user.id != user_id:
                # Se o usuário estiver banido e não for o próprio usuário logado
                return JsonResponse(
                    {
                        "id": user.id,
                        "username": "Usuário indisponível",
                        "first_name": "",
                        "last_name": "",
                        "email": "",
                        "foto": None,
                        "is_active": False,
                    },
                    status=200,
                )

            # Retorna informações completas
            return JsonResponse(
                {
                    "id": user.id,
                    "username": user.username,
                    "first_name": user.first_name
                    or (user.last_name if not user.first_name else "")
                    or user.username,
                    "last_name": (
                        "" if not user.first_name and user.last_name else user.last_name
                    ),
                    "email": (
                        user.email if request.user.id == user_id else ""
                    ),  # Só mostra email para o próprio usuário
                    "matricula": user.username if "@" not in user.username else None,
                    "foto": profile.profile_picture if profile else None,
                    "is_active": user.is_active,
                },
                status=200,
            )

        except User.DoesNotExist:
            return JsonResponse({"error": "Usuário não encontrado."}, status=404)


class UserStatsView(APIView):
    """
    Endpoint para obter estatísticas de um usuário.
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_description="Retorna estatísticas de um usuário",
        responses={
            200: openapi.Response(
                "Estatísticas do usuário",
                openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "items_lost": openapi.Schema(
                            type=openapi.TYPE_INTEGER, description="Número de itens perdidos"
                        ),
                        "items_found": openapi.Schema(
                            type=openapi.TYPE_INTEGER,
                            description="Número de itens encontrados",
                        ),
                    },
                ),
            ),
            404: "Usuário não encontrado",
        },
    )
    def get(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)

            # Conta itens encontrados e perdidos do usuário
            items_found = Item.objects.filter(user=user, status="found").count()
            items_lost = Item.objects.filter(user=user, status="lost").count()

            return JsonResponse(
                {
                    "items_found": items_found,
                    "items_lost": items_lost,
                },
                status=200,
            )

        except User.DoesNotExist:
            return JsonResponse({"error": "Usuário não encontrado."}, status=404)


class UserRecentItemsView(APIView):
    """
    Endpoint para obter itens recentes de um usuário.
    """

    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        operation_description="Retorna itens recentes de um usuário",
        responses={
            200: "Lista de itens recentes",
            404: "Usuário não encontrado",
        },
    )
    def get(self, request, user_id):
        try:
            user = User.objects.get(id=user_id)

            # Obtém os cinco itens mais recentes do usuário
            recent_items = Item.objects.filter(user=user).order_by("-created_at")[:5]

            items_data = []
            for item in recent_items:
                # Obter a primeira imagem do item (se houver)
                images = ItemImage.objects.filter(item=item)
                image_url = images[0].image_url if images.exists() else None

                items_data.append(
                    {
                        "id": item.id,
                        "title": item.name,
                        "status": item.status,
                        "created_at": item.created_at,
                        "image": image_url,
                    }
                )

            return JsonResponse(items_data, safe=False, status=200)

        except User.DoesNotExist:
            return JsonResponse({"error": "Usuário não encontrado."}, status=404)
