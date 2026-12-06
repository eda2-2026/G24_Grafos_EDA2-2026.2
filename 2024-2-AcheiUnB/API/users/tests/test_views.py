import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from users.models import Brand, Category, Color, Item, ItemImage, Location
from users.views import (
    MyItemsFoundView,
    MyItemsLostView,
)

User = get_user_model()


# =====================================================
# TESTES PARA UserListView (rota: /api/users/)
# =====================================================


class UserListViewTests(TestCase):
    def clean_up(self):
        User.objects.all().delete()

    def setUp(self):
        self.clean_up()
        self.client = Client()
        self.user1 = User.objects.create(username="user1", email="user1@example.com")
        self.user2 = User.objects.create(username="user2", email="user2@example.com")

    def test_list_all_users(self):
        response = self.client.get("/api/users/")
        assert response.status_code == 200
        data = json.loads(response.content.decode())
        assert len(data) == 2

    def test_get_single_user(self):
        response = self.client.get(f"/api/users/{self.user1.id}/")
        assert response.status_code == 200
        data = json.loads(response.content.decode())
        assert data["id"] == self.user1.id

    def test_get_single_user_not_found(self):
        response = self.client.get("/api/users/99999/")
        assert response.status_code == 404


# =====================================================
# TESTES PARA ItemViewSet (rota: /api/items/)
# =====================================================
class ItemViewSetTests(APITestCase):
    def clean_up(self):
        User.objects.all().delete()
        Category.objects.all().delete()
        Location.objects.all().delete()
        Color.objects.all().delete()
        Brand.objects.all().delete()
        Item.objects.all().delete()

    def setUp(self):
        self.clean_up()

        self.user = User.objects.create_user(
            username="testauth", email="test@auth.com", password="123"
        )
        self.client.force_authenticate(user=self.user)

        self.category = Category.objects.create(name="Eletrônicos")
        self.location = Location.objects.create(name="Biblioteca")
        self.color = Color.objects.create(name="Preto")
        self.brand = Brand.objects.create(name="Samsung")
        self.item_lost = Item.objects.create(
            name="Celular",
            description="Celular perdido na biblioteca",
            category=self.category,
            location=self.location,
            color=self.color,
            brand=self.brand,
            status="lost",
        )
        self.item_found = Item.objects.create(
            name="Fone de Ouvido",
            description="Fone encontrado no lab",
            category=self.category,
            location=self.location,
            color=self.color,
            brand=self.brand,
            status="found",
        )

    def test_list_all_items(self):
        response = self.client.get("/api/items/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 2

    def test_list_found_items(self):
        response = self.client.get("/api/items/found/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["name"] == "Fone de Ouvido"

    def test_list_lost_items(self):
        response = self.client.get("/api/items/lost/")
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["results"]) == 1
        assert response.data["results"][0]["name"] == "Celular"

    def test_get_paginated_response(self):
        response = self.client.get("/api/items/")
        assert response.status_code == status.HTTP_200_OK
        assert "total_found" in response.data
        assert "total_lost" in response.data

    @patch("users.views.find_and_notify_matches_task.apply_async")
    def test_create_item_calls_schedule_match_task(self, mock_task):
        data = {
            "name": "Notebook",
            "description": "Notebook perdido",
            "category": self.category.id,
            "location": self.location.id,
            "color": self.color.id,
            "brand": self.brand.id,
            "status": "lost",
        }
        response = self.client.post("/api/items/", data, format="json")
        assert response.status_code == 201
        mock_task.assert_called_once()

    @patch("users.views.find_and_notify_matches_task.apply_async")
    def test_update_item_calls_schedule_match_task(self, mock_task):
        data = {"name": "Celular atualizado", "status": "lost"}
        response = self.client.patch(f"/api/items/{self.item_lost.id}/", data, format="json")
        assert response.status_code == 200
        mock_task.assert_called_once()

    @patch("users.views.find_and_notify_matches_task.apply_async")
    def test_item_moves_between_the_gama_list_and_the_darcy_map(self, mock_task):
        item_url = f"/api/items/{self.item_lost.id}/"
        response = self.client.patch(
            item_url,
            {
                "campus": "darcy",
                "latitude": "-15.763200",
                "longitude": "-47.870000",
                "graph_node_id": "icc_center",
            },
            format="json",
        )

        assert response.status_code == 200
        assert response.data["location"] is None
        self.item_lost.refresh_from_db()
        assert self.item_lost.campus == "darcy"
        assert self.item_lost.graph_node_id == "icc_center"
        assert str(self.item_lost.latitude) == "-15.763200"
        assert str(self.item_lost.longitude) == "-47.870000"

        response = self.client.patch(
            item_url,
            {
                "campus": "gama",
                "location": self.location.id,
                "latitude": "",
                "longitude": "",
                "graph_node_id": "",
            },
            format="multipart",
        )

        assert response.status_code == 200
        self.item_lost.refresh_from_db()
        assert self.item_lost.campus == "gama"
        assert self.item_lost.location_id == self.location.id
        assert self.item_lost.latitude is None
        assert self.item_lost.longitude is None
        assert self.item_lost.graph_node_id is None

    def test_item_rejects_coordinates_or_node_that_do_not_belong_to_darcy(self):
        item = {
            "name": "Chave",
            "campus": "darcy",
            "latitude": "-15.763200",
            "longitude": "-47.870000",
            "graph_node_id": "icc_center",
        }
        for changes, error_field in [
            ({"graph_node_id": "uac"}, "graph_node_id"),
            ({"latitude": "-15.989600"}, "campus"),
            ({"campus": "gama", "location": self.location.id}, "campus"),
        ]:
            with self.subTest(changes=changes):
                response = self.client.post("/api/items/", {**item, **changes}, format="json")
                assert response.status_code == 400
                assert error_field in response.data


# =====================================================
# TESTES PARA MyItemsLostView e MyItemsFoundView
# (rotas: /api/items/lost/my-items/ e /api/items/found/my-items/)
# =====================================================
class MyItemsViewTests(APITestCase):
    def clean_up(self):
        User.objects.all().delete()
        Category.objects.all().delete()
        Location.objects.all().delete()
        Color.objects.all().delete()
        Brand.objects.all().delete()
        Item.objects.all().delete()

    def setUp(self):
        self.clean_up()

        self.user = User.objects.create_user(
            username="myuser", email="myuser@example.com", password="1234"
        )
        self.category = Category.objects.create(name="Eletrônicos")
        self.location = Location.objects.create(name="Biblioteca")
        self.color = Color.objects.create(name="Preto")
        self.brand = Brand.objects.create(name="Samsung")
        self.item_lost = Item.objects.create(
            name="Celular",
            description="Celular perdido",
            category=self.category,
            location=self.location,
            color=self.color,
            brand=self.brand,
            status="lost",
            user=self.user,
        )
        self.item_found = Item.objects.create(
            name="Notebook",
            description="Notebook encontrado",
            category=self.category,
            location=self.location,
            color=self.color,
            brand=self.brand,
            status="found",
            user=self.user,
        )

    def test_my_lost_items(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/api/items/lost/my-items/")
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["name"] == "Celular"

    def test_my_found_items(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/api/items/found/my-items/")
        assert response.status_code == 200
        assert len(response.data) == 1
        assert response.data[0]["name"] == "Notebook"

    def test_my_lost_items_no_auth(self):
        from rest_framework.permissions import IsAuthenticated

        with patch.object(MyItemsFoundView, "permission_classes", [IsAuthenticated]):
            response = self.client.get("/api/items/found/my-items/")
            assert response.status_code == 401

    def test_my_found_items_no_auth(self):
        from rest_framework.permissions import IsAuthenticated

        with patch.object(MyItemsLostView, "permission_classes", [IsAuthenticated]):
            response = self.client.get("/api/items/lost/my-items/")
            assert response.status_code == 401


# =====================================================
# TESTES PARA ItemImageViewSet (rota: /api/items/<item_id>/images/)
# =====================================================
class ItemImageViewSetTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("imguser", "img@example.com", "pass123")
        self.client.force_authenticate(user=self.user)
        self.item = Item.objects.create(
            name="Celular", description="Celular perdido", status="lost"
        )
        self.image = ItemImage.objects.create(
            item=self.item, image_url="http://example.com/image.jpg"
        )

    def test_list_images(self):
        response = self.client.get(f"/api/items/{self.item.id}/images/")
        assert response.status_code == 200
        results = response.data.get("results", response.data)
        assert len(results) == 1

    @patch("cloudinary.uploader.upload")
    def test_create_image_success(self, mock_cloudinary_upload):
        mock_cloudinary_upload.return_value = {"secure_url": "http://cloudinary.com/test.jpg"}
        fake_img = SimpleUploadedFile("fake.jpg", b"fakeimage", content_type="image/jpeg")
        response = self.client.post(
            f"/api/items/{self.item.id}/images/", {"image": fake_img}, format="multipart"
        )
        assert response.status_code == 201
        assert ItemImage.objects.count() == 2

    def test_create_image_no_file(self):
        response = self.client.post(
            f"/api/items/{self.item.id}/images/", {}, format="multipart"
        )
        assert response.status_code == 400
        assert "No image provided" in str(response.data)

    def test_create_image_max_images_reached(self):
        ItemImage.objects.create(item=self.item, image_url="http://example.com/image2.jpg")
        fake_img = SimpleUploadedFile("third.jpg", b"thirdimage", content_type="image/jpeg")
        response = self.client.post(
            f"/api/items/{self.item.id}/images/", {"image": fake_img}, format="multipart"
        )
        assert response.status_code == 400
        assert "Você pode adicionar no máximo 2 imagens" in str(response.data)

    def test_create_image_item_not_found(self):
        response = self.client.post(
            "/api/items/9999/images/", {"image_url": "some_url"}, format="json"
        )
        assert response.status_code == 404

    @patch("cloudinary.uploader.upload", side_effect=Exception("Erro no upload Cloudinary"))
    def test_create_image_cloudinary_error(self, mock_cloud):
        fake_img = SimpleUploadedFile("fail.jpg", b"fail", content_type="image/jpeg")
        response = self.client.post(
            f"/api/items/{self.item.id}/images/", {"image": fake_img}, format="multipart"
        )
        assert response.status_code == 500
        assert "Erro no upload Cloudinary" in str(response.data)


# =====================================================
# TESTES PARA UserDetailView (rota: /api/auth/user/)
# =====================================================
class UserDetailViewNoProfileTests(APITestCase):
    def setUp(self):
        User.objects.all().delete()
        self.user_no_profile = User.objects.create_user(
            username="noprofile", email="noprofile@example.com"
        )

    def test_get_user_details_no_profile(self):
        self.client.force_authenticate(user=self.user_no_profile)
        response = self.client.get("/api/auth/user/")
        assert response.status_code == 200
        assert response.data["foto"] is None


# =====================================================
# TESTES PARA UserValidateView (rota: /api/auth/validate/)
# =====================================================
class UserValidateViewTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user("testvalidate", "test@validate.com", "pwd")

    def test_user_validate_success(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/api/auth/validate/")
        assert response.status_code == 200
        assert response.data == {"message": "Token válido"}

    def test_user_validate_unauthorized(self):
        response = self.client.get("/api/auth/validate/")
        assert response.status_code == 401


# =====================================================
# TESTES PARA CategoryViewSet (rota: /api/categories/)
# =====================================================
class CategoryViewSetTests(APITestCase):
    def clean_up(self):
        Category.objects.all().delete()

    def setUp(self):
        self.clean_up()
        self.user = User.objects.create_user("catuser", "cat@example.com", "catpwd")
        self.client.force_authenticate(user=self.user)
        self.category = Category.objects.create(name="Eletrônicos")

    def test_list_categories(self):
        response = self.client.get("/api/categories/")
        assert response.status_code == 200

        if isinstance(response.data, list):

            assert len(response.data) == 1
        else:
            assert len(response.data["results"]) == 1

    def test_create_category(self):
        data = {"name": "Livros"}
        response = self.client.post("/api/categories/", data, format="json")
        assert response.status_code == 400
        assert Category.objects.count() == 1

    def test_retrieve_category(self):
        response = self.client.get(f"/api/categories/{self.category.id}/")
        assert response.status_code == 200
        assert response.data["name"] == "Eletrônicos"

    def test_update_category(self):
        data = {"name": "Eletrônicos 2.0"}
        response = self.client.patch(
            f"/api/categories/{self.category.id}/", data, format="json"
        )
        assert response.status_code == 200
        assert response.data["name"] == "Eletrônicos 2.0"

    def test_delete_category(self):
        response = self.client.delete(f"/api/categories/{self.category.id}/")
        assert response.status_code == 204
        assert Category.objects.count() == 0


# =====================================================
# TESTES PARA microsoft_login e microsoft_callback
# (rotas: /microsoft/login/ e /microsoft/callback/)
# =====================================================
@override_settings(MICROSOFT_CLIENT_ID="example-id", MICROSOFT_CLIENT_SECRET="example-secret")
class MicrosoftLoginTests(TestCase):
    @patch("users.views.ConfidentialClientApplication")
    def test_microsoft_login_redirect(self, mock_app):
        mock_app.return_value.initiate_auth_code_flow.return_value = {
            "auth_uri": "https://login.microsoftonline.com/common/oauth2/v2.0/authorize?state=state123",
            "state": "state123",
        }
        response = self.client.get("/microsoft/login/")
        assert response.status_code == 302
        assert "domain_hint" not in response.url
        assert mock_app.call_args.kwargs["authority"].endswith("/common")
        assert self.client.session["microsoft_auth_flow"]["state"] == "state123"


@override_settings(MICROSOFT_CLIENT_ID="example-id", MICROSOFT_CLIENT_SECRET="example-secret")
class MicrosoftCallbackTests(TestCase):
    def setUp(self):
        session = self.client.session
        session["microsoft_auth_flow"] = {"state": "state123"}
        session.save()
        self.callback = "/accounts/microsoft/login/callback/?code=testcode&state=state123"

    def test_microsoft_callback_no_code(self):
        response = self.client.get("/microsoft/callback/")
        assert response.status_code == 400
        assert response.json()["error"] == "Código de autorização não fornecido."

    @patch("users.views.ConfidentialClientApplication")
    def test_microsoft_callback_rejects_wrong_state(self, mock_app):
        response = self.client.get(self.callback.replace("state123", "wrong-state"))
        assert response.status_code == 400
        mock_app.assert_not_called()

    @patch("users.views.ConfidentialClientApplication")
    def test_microsoft_callback_token_error(self, mock_app):
        mock_app.return_value.acquire_token_by_auth_code_flow.return_value = {}
        response = self.client.get(self.callback)
        assert response.status_code == 400
        assert response.json()["error"] == "Falha ao adquirir token de acesso."

    @patch("users.views.get_user_photo", return_value=None)
    @patch("users.tasks.send_welcome_email.delay")
    @patch("users.views.fetch_user_data", return_value={"userPrincipalName": "user@example.net"})
    @patch("users.views.ConfidentialClientApplication")
    def test_callback_signs_in_account_outside_unb(self, mock_app, mock_fetch, mock_email, mock_photo):
        mock_app.return_value.acquire_token_by_auth_code_flow.return_value = {"access_token": "token123"}
        response = self.client.get(self.callback)
        assert response.status_code == 302
        assert self.client.get("/api/auth/validate/").status_code == 200
        assert User.objects.get(email="user@example.net").has_usable_password() is False
        assert self.client.get(self.callback).status_code == 400


# =====================================================
# TESTES PARA DeleteUserView (rota: /delete-user/<id>/)
# =====================================================
class DeleteUserViewTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create(username="testuser", email="test@example.com")
        self.admin = User.objects.create_superuser(username="administrator")
        self.client.force_login(self.admin)

    def test_delete_user(self):
        response = self.client.delete(f"/delete-user/{self.user.id}/")
        assert response.status_code == 200
        assert not User.objects.filter(pk=self.user.pk).exists()

    def test_delete_user_not_found(self):
        response = self.client.delete("/delete-user/99999/")
        assert response.status_code == 404
        data = json.loads(response.content.decode())
        # Atualizamos a mensagem esperada para incluir o ponto final.
        assert data.get("error") == "Usuário não encontrado."


# =====================================================
# TESTES PARA TestUserView (rota: /api/test-user/)
# =====================================================
class TestUserViewTests(APITestCase):
    def setUp(self):
        admin = User.objects.create_superuser(username="administrator")
        self.client.force_authenticate(user=admin)

    def test_create_user(self):
        data = {
            "username": "testuser",
            "email": "test@example.com",
            "first_name": "Test",
            "last_name": "User",
            "password": "testpassword",
        }
        response = self.client.post("/api/test-user/", data, format="json")
        assert response.status_code == 201
        assert User.objects.filter(username="testuser").exists()

    def test_list_users(self):
        User.objects.create(username="testuser", email="test@example.com")
        response = self.client.get("/api/test-user/")
        assert response.status_code == 200
        assert any(user["username"] == "testuser" for user in response.data)

    @patch(
        "users.views.User.objects.update_or_create", side_effect=Exception("Erro ao salvar")
    )
    def test_create_user_fails(self, mock_update):
        data = {
            "username": "failuser",
            "email": "fail@example.com",
            "first_name": "Fail",
            "last_name": "User",
        }
        response = self.client.post("/api/test-user/", data, format="json")
        assert response.status_code == 500
        assert "Erro ao salvar" in str(response.data)


# =====================================================
# TESTES PARA save_or_update_user
# =====================================================
class SaveOrUpdateUserTests(TestCase):
    @patch("users.views.upload_images_to_cloudinary.delay")
    @patch("users.views.get_user_photo", return_value=b"fakephoto")
    def test_save_or_update_user_creates(self, mock_photo, mock_upload):
        from users.views import save_or_update_user

        user_data = {
            "userPrincipalName": "new@example.com",
            "givenName": "New",
            "surname": "User",
        }
        user, created = save_or_update_user(user_data, access_token="abc123")
        assert created
        assert user.email == "new@example.com"
        mock_upload.assert_called_once()

    @patch("users.views.upload_images_to_cloudinary.delay")
    @patch("users.views.get_user_photo", return_value=None)
    def test_save_or_update_user_updates(self, mock_photo, mock_upload):
        from users.views import save_or_update_user

        existing_user = User.objects.create(
            email="existing@example.com",
            username="existing",
            first_name="Exist",
            last_name="User",
        )
        user_data = {
            "userPrincipalName": "existing@example.com",
            "givenName": "UpdatedFirstName",
            "surname": "UpdatedLastName",
        }
        user, created = save_or_update_user(user_data, access_token="abc123")
        assert not created
        assert user.id == existing_user.id
        assert user.first_name == "UpdatedFirstName"
        assert user.last_name == "UpdatedLastName"
        mock_upload.assert_not_called()
