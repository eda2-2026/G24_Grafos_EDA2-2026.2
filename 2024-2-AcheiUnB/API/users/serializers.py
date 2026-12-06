from rest_framework import serializers

from .campus_graph import get_campus_graph
from .models import Brand, Category, Color, Item, ItemImage, Location
from .tasks import remove_images_from_item, upload_images_to_cloudinary


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "category_id"]


class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ["id", "name", "location_id"]


class ColorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Color
        fields = ["id", "name", "color_id"]


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ["id", "name", "brand_id"]


class ItemImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ItemImage
        fields = ["id", "image_url", "item"]
        extra_kwargs = {"item": {"read_only": True}}


class ItemSerializer(serializers.ModelSerializer):
    images = serializers.ListField(
        child=serializers.ImageField(allow_empty_file=False),
        write_only=True,
        required=False,
    )
    remove_images = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False
    )
    image_urls = serializers.SerializerMethodField(read_only=True)
    image_ids = serializers.SerializerMethodField(read_only=True)
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    barcode = serializers.CharField(read_only=True)
    category_name = serializers.SerializerMethodField()
    location_name = serializers.SerializerMethodField()
    color_name = serializers.SerializerMethodField()
    brand_name = serializers.SerializerMethodField()
    location = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(), required=False, allow_null=True
    )

    class Meta:
        model = Item
        fields = [
            "id",
            "barcode",
            "name",
            "user_id",
            "description",
            "category",
            "category_name",
            "location",
            "location_name",
            "campus",
            "latitude",
            "longitude",
            "graph_node_id",
            "color",
            "color_name",
            "brand",
            "brand_name",
            "status",
            "found_lost_date",
            "created_at",
            "images",
            "remove_images",
            "image_urls",
            "image_ids",
        ]

    def validate(self, attrs):
        for field in ("campus", "graph_node_id"):
            if attrs.get(field) == "":
                attrs[field] = None

        campus = attrs.get("campus", getattr(self.instance, "campus", None))
        latitude = attrs.get("latitude", getattr(self.instance, "latitude", None))
        longitude = attrs.get("longitude", getattr(self.instance, "longitude", None))
        graph_node_id = attrs.get(
            "graph_node_id", getattr(self.instance, "graph_node_id", None)
        )

        if (latitude is None) != (longitude is None):
            raise serializers.ValidationError(
                "Latitude e longitude devem ser informadas juntas."
            )

        if campus == "darcy":
            if latitude is None:
                raise serializers.ValidationError(
                    {"latitude": "Marque a localização no mapa do Campus Darcy Ribeiro."}
                )
            graph = get_campus_graph(campus)
            if graph_node_id not in graph.nodes:
                raise serializers.ValidationError(
                    {"graph_node_id": "Selecione um ponto válido do grafo do campus."}
                )
            if not graph.contains_coordinates(float(latitude), float(longitude)):
                raise serializers.ValidationError(
                    {"campus": "As coordenadas estão fora do campus selecionado."}
                )
            attrs["location"] = None
        elif campus == "gama":
            if latitude is not None or graph_node_id:
                raise serializers.ValidationError(
                    {"campus": "O Campus Gama usa apenas a lista de locais cadastrados."}
                )
            location = attrs.get("location", getattr(self.instance, "location", None))
            if location is None:
                raise serializers.ValidationError(
                    {"location": "Selecione um local cadastrado do Campus Gama."}
                )
        elif latitude is not None or graph_node_id:
            raise serializers.ValidationError({"campus": "Selecione o campus da localização."})

        return attrs

    def validate_images(self, value):
        for image in value:
            if not hasattr(image, "file"):
                raise serializers.ValidationError(
                    "Cada item em 'images' deve ser um arquivo válido."
                )
        return value

    def create(self, validated_data):
        images = validated_data.pop("images", [])
        MAX_IMAGES = 2

        if len(images) > MAX_IMAGES:
            raise serializers.ValidationError(
                f"Você pode adicionar no máximo {MAX_IMAGES} imagens."
            )

        item = super().create(validated_data)

        if images:
            upload_images_to_cloudinary.delay(item.id, [image.file.read() for image in images])

        return item

    def update(self, instance, validated_data):
        remove_images = validated_data.pop("remove_images", [])
        if remove_images:
            remove_images_from_item.delay(remove_images)

        images = validated_data.pop("images", [])
        MAX_IMAGES = 2

        if instance.images.count() + len(images) > MAX_IMAGES:
            raise serializers.ValidationError(
                f"Você pode adicionar no máximo {MAX_IMAGES} imagens."
            )

        if images:
            upload_images_to_cloudinary.delay(
                instance.id, [image.file.read() for image in images]
            )

        return super().update(instance, validated_data)

    def get_category_name(self, obj):
        return obj.category.name if obj.category else None

    def get_location_name(self, obj):
        return obj.location.name if obj.location else None

    def get_color_name(self, obj):
        return obj.color.name if obj.color else None

    def get_brand_name(self, obj):
        return obj.brand.name if obj.brand else None

    def get_image_urls(self, obj):
        return [image.image_url for image in obj.images.all()]

    def get_image_ids(self, obj):
        return [image.id for image in obj.images.all()]
