from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.authtoken.serializers import AuthTokenSerializer
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response


@api_view(["POST"])
@authentication_classes([])  # no session here, so no CSRF check on login
@permission_classes([AllowAny])
def login(request):
    """Trade a username and password for the token the mobile app keeps."""
    serializer = AuthTokenSerializer(data=request.data, context={"request": request})
    serializer.is_valid(raise_exception=True)
    user = serializer.validated_data["user"]
    token, _ = Token.objects.get_or_create(user=user)
    return Response({
        "token": token.key,
        "username": user.get_username(),
        "is_superuser": user.is_superuser,
    })


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout(request):
    """Delete the caller's token so a copy left on the phone stops working."""
    Token.objects.filter(user=request.user).delete()
    return Response(status=status.HTTP_204_NO_CONTENT)
