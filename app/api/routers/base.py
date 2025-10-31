from typing import TypeVar, Generic, Type, List, Callable

from fastapi import APIRouter
from pydantic import BaseModel
from starlette import status

from api import UOWDepends, UserDepends
from configuration import Configuration
from db.models import DefaultModel

from services.common.base import BaseService, BaseSecureService
from services.err.unauthorized import NoPermissionsError
from services.err.not_found import NotFoundError

T = TypeVar('T', bound=DefaultModel)


class BaseCRUD(Generic[T]):
    _model_cls: Type[T]
    _service: Type[BaseService[T]]

    _create_model: Type[BaseModel] = None
    _update_model: Type[BaseModel] = None

    _prefix = ""
    _tags: list = None

    # Descriptions for default methods
    _desc_create = "Creates new {model_name}"
    _desc_get = "Finds {model_name} by id"
    _desc_get_all = "Finds all {model_name}(s) by offset and limits"
    _desc_delete = "Deletes {model_name} by id"
    _desc_update = "Updates {model_name} by id"

    _name_create = "Create new {model_name}"
    _name_get = "Find {model_name} by id"
    _name_get_all = "Finds all {model_name}(s) by offset and limits"
    _name_delete = "Deletes {model_name} by id"
    _name_update = "Updates {model_name} by id"

    _func_create = True
    _func_get = True
    _func_get_all = True
    _func_update = True
    _func_delete = True

    _common_custom_responses = {}

    _default_create_func_responses = {}
    _default_get_func_responses = {
        404: NotFoundError().example(
            description="Object not found"
        )
    }
    _default_get_all_func_responses = {
        404: NotFoundError().example(
            description="Objects not found"
        )
    }
    _default_update_func_responses = {
        404: NotFoundError().example(
            description="Object not found"
        )
    }
    _default_delete_func_responses = {
        404: NotFoundError().example(
            description="Object not found"
        )
    }

    _custom_create_func_responses = {}
    _custom_get_func_responses = {}
    _custom_get_all_func_responses = {}
    _custom_update_func_responses = {}
    _custom_delete_func_responses = {}

    _response_model_create: Type[BaseModel] = None
    _response_model_update: Type[BaseModel] = None
    _response_model_get: Type[BaseModel] = None
    _response_model_get_all: Type[BaseModel] = None

    def __init__(self, conf: Configuration):

        self._check_for_models()

        self.router = APIRouter(
            tags=self._tags,
            prefix=self._prefix
        )

        if self._func_create:
            self.router.post(
                "/create",
                status_code=status.HTTP_201_CREATED,
                response_model=self._model_cls
                if not self._response_model_create else self._response_model_create,
                name=self._name_create.format(model_name=self._model_cls.__name__),
                description=self._desc_create.format(model_name=self._model_cls.__name__),
                responses=self._common_custom_responses |
                          self._default_create_func_responses |  # noqa
                          self._custom_create_func_responses
            )(self._create_item())

        if self._func_get:
            self.router.get(
                "/",
                status_code=status.HTTP_200_OK,
                response_model=self._model_cls
                if not self._response_model_get else self._response_model_get,
                name=self._name_get.format(model_name=self._model_cls.__name__),
                description=self._desc_get.format(model_name=self._model_cls.__name__),
                responses=self._common_custom_responses |
                          self._default_get_func_responses |  # noqa
                          self._custom_get_func_responses
            )(self._get_item_by_id())

        if self._func_get_all:
            self.router.get(
                "/get_all",
                status_code=status.HTTP_200_OK,
                response_model=List[self._model_cls]
                if not self._response_model_get_all else List[self._response_model_get_all],
                name=self._name_get_all.format(model_name=self._model_cls.__name__),
                description=self._desc_get_all.format(model_name=self._model_cls.__name__),
                responses=self._common_custom_responses |
                          self._default_get_all_func_responses |  # noqa
                          self._custom_get_all_func_responses
            )(self._get_all_items())

        if self._func_update:
            self.router.put(
                "/update",
                status_code=status.HTTP_200_OK,
                response_model=self._model_cls
                if not self._response_model_update else self._response_model_update,
                name=self._name_update.format(model_name=self._model_cls.__name__),
                description=self._desc_update.format(model_name=self._model_cls.__name__),
                responses=self._common_custom_responses |
                          self._default_update_func_responses |  # noqa
                          self._custom_update_func_responses
            )(self._update_item_by_id())

        if self._func_delete:
            self.router.delete(
                "/delete",
                status_code=status.HTTP_204_NO_CONTENT,
                name=self._name_delete.format(model_name=self._model_cls.__name__),
                description=self._desc_delete.format(model_name=self._model_cls.__name__),
                responses=self._common_custom_responses |
                          self._default_delete_func_responses |
                          self._custom_delete_func_responses
            )(self._delete_item_by_id())

    def _check_for_models(self) -> None:
        if self._create_model is None:
            self._create_model = self._model_cls.model_for_create()
        if self._update_model is None:
            self._update_model = self._model_cls.model_for_update()

    def _get_service(self, *args, **kwargs) -> BaseService[T]:
        return self._service(uow=kwargs['uow'])

    def _create_item(self) -> Callable:
        async def create_item(
                create_data: self._create_model,
                uow: UOWDepends,
        ) -> T:
            result = await self._get_service(uow=uow).create(**create_data.model_dump())
            return result

        return create_item

    def _get_item_by_id(self) -> Callable:
        async def get_item_by_id(item_id: int, uow: UOWDepends) -> T:
            return await self._get_service(uow=uow).get_one_by_id(item_id)

        return get_item_by_id

    def _get_all_items(self) -> Callable:
        async def get_all_items(
                uow: UOWDepends,
                offset: int | None = None,
                limit: int | None = None
        ) -> List[T]:
            return await self._get_service(uow=uow).get_all(offset, limit)

        return get_all_items

    def _update_item_by_id(self) -> Callable:
        async def update_item_by_id(update_data: self._update_model, uow: UOWDepends) -> T:
            return await self._get_service(uow=uow).update_by_id(**update_data.model_dump(exclude_unset=True))

        return update_item_by_id

    def _delete_item_by_id(self) -> Callable:
        async def delete_item_by_id(item_id: int, uow: UOWDepends) -> None:
            return await self._get_service(uow=uow).delete_by_id(item_id)

        return delete_item_by_id


class BaseSecureCRUD(BaseCRUD[T]):
    _service: Type[BaseSecureService[T]]

    _common_custom_responses = {
        403: NoPermissionsError().example(
            description='The user does not have permission to perform this operation.'
        )
    }

    def _get_service(self, *args, **kwargs) -> BaseSecureService:
        return self._service(*args, **kwargs)

    def _create_item(self) -> Callable:
        async def create_item(
                create_data: self._create_model,
                uow: UOWDepends,
                user_data: UserDepends
        ) -> T:
            return await self._get_service(uow=uow).create(**create_data.model_dump())

        return create_item

    def _get_item_by_id(self) -> Callable:
        async def get_item_by_id(item_id: int, uow: UOWDepends, user_data: UserDepends) -> T:
            return await self._get_service(uow=uow).get_one_by_id(item_id)

        return get_item_by_id

    def _get_all_items(self) -> Callable:
        async def get_all_items(
                uow: UOWDepends,
                user_data: UserDepends,
                offset: int | None = None,
                limit: int | None = None
        ) -> List[T]:
            return await self._get_service(uow=uow).get_all(offset, limit)

        return get_all_items

    def _update_item_by_id(self) -> Callable:
        async def update_item_by_id(update_data: self._update_model, uow: UOWDepends, user_data: UserDepends) -> T:
            return await self._get_service(uow=uow).update_by_id(**update_data.model_dump(exclude_unset=True))

        return update_item_by_id

    def _delete_item_by_id(self) -> Callable:
        async def delete_item_by_id(item_id: int, uow: UOWDepends, user_data: UserDepends) -> None:
            return await self._get_service(uow=uow).delete_by_id(item_id)

        return delete_item_by_id
