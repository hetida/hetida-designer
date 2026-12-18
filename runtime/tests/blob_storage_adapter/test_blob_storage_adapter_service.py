from unittest import mock

import boto3
import pytest
from moto import mock_aws

from hetdesrun.adapters.blob_storage.authentication import Credentials
from hetdesrun.adapters.blob_storage.exceptions import StorageAuthenticationError
from hetdesrun.adapters.blob_storage.models import BucketName
from hetdesrun.adapters.blob_storage.service import (
    ensure_bucket_exists,
    get_object_key_strings_in_bucket,
    get_s3_client,
    get_session,
)
from hetdesrun.adapters.exceptions import AdapterConnectionError


@pytest.mark.asyncio
async def test_blob_storage_service_get_session() -> None:
    with (
        mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_credentials",
            return_value=Credentials(
                access_key_id="some_id",
                secret_access_key="some_key",  # noqa: S106
                session_token="some_token",  # noqa: S106
            ),
        ),
        mock_aws(),
    ):
        session = await get_session()
        boto3_credentials = session.get_credentials()
        assert boto3_credentials.access_key == "some_id"
        assert boto3_credentials.secret_key == "some_key"  # noqa: S105
        assert boto3_credentials.token == "some_token"  # noqa: S105
        assert session.region_name == "eu-central-1"


@pytest.mark.asyncio
async def test_blob_storage_service_get_s3_client() -> None:
    with (
        mock_aws(),
        mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_session",
            return_value=boto3.Session(
                aws_access_key_id="some_key_id",
                aws_secret_access_key="some_key",  # noqa: S106
                aws_session_token="some_token",  # noqa: S106
                region_name="eu-central-1",
            ),
        ),
    ):
        with mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_blob_adapter_config",
            return_value=mock.Mock(endpoint_url="invalid_endpoint_url"),
        ):
            with pytest.raises(StorageAuthenticationError) as exc_info:
                await get_s3_client()
            assert "The string 'invalid_endpoint_url' is no valid endpoint url!" in str(
                exc_info.value
            )

        with mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_blob_adapter_config",
            return_value=mock.Mock(endpoint_url="http://localhost:9000"),
        ):
            await get_s3_client()


@pytest.mark.asyncio
async def test_blob_storage_service_get_s3_client_caches_and_rebuilds_on_credential_change() -> (
    None
):
    def make_session(session_token: str) -> boto3.Session:
        return boto3.Session(
            aws_access_key_id="some_key_id",
            aws_secret_access_key="some_key",  # noqa: S106
            aws_session_token=session_token,
            region_name="eu-central-1",
        )

    with (
        mock_aws(),
        mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_blob_adapter_config",
            return_value=mock.Mock(endpoint_url="http://localhost:9000", anonymous=False),
        ),
    ):
        with mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_session",
            return_value=make_session("token_1"),
        ):
            client_a = await get_s3_client()
            client_b = await get_s3_client()
            # identical credentials -> the same cached client object is reused
            assert client_a is client_b

        with mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_session",
            return_value=make_session("token_2"),
        ):
            # rotated session token -> a new client is built
            client_c = await get_s3_client()
            assert client_c is not client_a


@pytest.mark.asyncio
async def test_ensure_bucket_exists() -> None:
    with mock_aws():
        client_mock = boto3.client("s3", region_name="us-east-1")
        with mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_s3_client",
            return_value=client_mock,
        ):
            with (
                mock.patch(
                    "hetdesrun.adapters.blob_storage.service.get_blob_adapter_config",
                    return_value=mock.Mock(allow_bucket_creation=False),
                ),
                pytest.raises(AdapterConnectionError, match=r"bucket.* does not exist"),
            ):
                ensure_bucket_exists(
                    s3_client=client_mock,
                    bucket_name=BucketName("bucket_name"),
                )

            ensure_bucket_exists(
                s3_client=client_mock,
                bucket_name=BucketName("bucket_name"),
            )


@pytest.mark.asyncio
async def test_blob_storage_service_get_object_key_strings_in_bucket() -> None:
    with mock_aws():
        client_mock = boto3.client("s3", region_name="eu-central-1")
        client_mock.create_bucket(
            Bucket="bucket-without-objects-name",
            CreateBucketConfiguration={"LocationConstraint": "eu-central-1"},
        )
        client_mock.create_bucket(
            Bucket="bucket-with-objects-name",
            CreateBucketConfiguration={"LocationConstraint": "eu-central-1"},
        )
        client_mock.put_object(Bucket="bucket-with-objects-name", Key="key")
        with mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_s3_client",
            return_value=client_mock,
        ):
            with (
                mock.patch(
                    "hetdesrun.adapters.blob_storage.service.get_blob_adapter_config",
                    return_value=mock.Mock(allow_bucket_creation=False),
                ),
                pytest.raises(AdapterConnectionError, match=r"bucket.* does not exist"),
            ):
                await get_object_key_strings_in_bucket(BucketName("non_existent_bucket_name"))

            empty_object_key_string_list = await get_object_key_strings_in_bucket(
                BucketName("bucket-without-objects-name")
            )
            assert empty_object_key_string_list == []

            object_key_string_list = await get_object_key_strings_in_bucket(
                BucketName("bucket-with-objects-name")
            )
            assert object_key_string_list == ["key"]


@pytest.mark.asyncio
async def test_blob_storage_service_get_object_key_strings_in_bucket_beyond_1000_objects() -> None:
    a_keys = [f"A_{i:04d}" for i in range(1003)]
    b_keys = ["B_0000", "B_0001"]
    with mock_aws():
        client_mock = boto3.client("s3", region_name="eu-central-1")
        client_mock.create_bucket(
            Bucket="bucket-name",
            CreateBucketConfiguration={"LocationConstraint": "eu-central-1"},
        )
        for key in a_keys + b_keys:
            client_mock.put_object(Bucket="bucket-name", Key=key)
        # A single ListObjectsV2 request returns 1000 keys at most
        assert client_mock.list_objects_v2(Bucket="bucket-name")["IsTruncated"] is True

        with mock.patch(
            "hetdesrun.adapters.blob_storage.service.get_s3_client",
            return_value=client_mock,
        ):
            assert await get_object_key_strings_in_bucket(BucketName("bucket-name")) == (
                a_keys + b_keys
            )
            assert (
                await get_object_key_strings_in_bucket(BucketName("bucket-name"), prefix="A_")
                == a_keys
            )
            assert (
                await get_object_key_strings_in_bucket(BucketName("bucket-name"), prefix="B_")
                == b_keys
            )
            assert (
                await get_object_key_strings_in_bucket(BucketName("bucket-name"), prefix="C_") == []
            )
