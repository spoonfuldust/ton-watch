from jwt import ExpiredSignatureError
from jwt.exceptions import PyJWTError

from configuration import Configuration
from schemas.auth import UserData
from services.err.unauthorized import NoPermissionsError
from utils.jwt import get_user_data_from_jwt


async def get_user_data_from_token(url_path: str, jwt_token: str, conf: Configuration) -> UserData | None:
    """
    Check user for access to current url and raises Error if there are no access
    url format `/api/<service_name>/<role>`
    This function checks <role> state

    :param url_path: path for checking access
    :param jwt_token: jwt token
    :param conf: configuration object
    :return: UserData object or NoPermissionsError
    """
    try:
        path_parts = url_path.split("/")
        if len(path_parts) < 4:
            NoPermissionsError().err()
        request_prefix = path_parts[3]
    except Exception:
        NoPermissionsError().err()
    
    try:
        user_data = get_user_data_from_jwt(jwt_token, conf.jwt.secret_key.get_secret_value())
    except ExpiredSignatureError:
        NoPermissionsError().expired_token_err()
    except PyJWTError:
        NoPermissionsError().invalid_token_err()
    
    if user_data.is_super_admin or request_prefix == 'user':
        return user_data
    
    # Check prefixes if they exist
    if hasattr(user_data, 'prefixes'):
        for prefix in user_data.prefixes:
            if request_prefix == prefix:
                return user_data
    
    NoPermissionsError().err()
