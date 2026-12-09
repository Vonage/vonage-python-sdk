from os.path import abspath

import pytest
import responses
from pydantic import ValidationError
from vonage_http_client import HttpClient
from vonage_video import (
    AudioConnectorOptions,
    AudioConnectorWebSocket,
    AudioSampleRate,
    TokenOptions,
    TokenRole,
    Video,
)
from vonage_video.models.audio_connector import AudioTransportConfiguration
from vonage_video.models.enums import (
    AudioTransportEncoding,
    AudioTransportTransport,
    SubscriptionMode,
)

from testutils import build_response, get_mock_jwt_auth

path = abspath(__file__)


video = Video(HttpClient(get_mock_jwt_auth()))


def test_audio_connector_options_model():
    options_no_flag = AudioConnectorOptions(
        session_id='test_session_id',
        token='test_token',
        websocket=AudioConnectorWebSocket(
            uri='test_uri',
            streams=['test_stream_id'],
            headers={'test_header': 'test_value'},
            audio_rate=AudioSampleRate.KHZ_16,
        ),
    )
    websocket_dict = options_no_flag.model_dump(by_alias=True)["websocket"]
    assert "bidirectional" not in websocket_dict
    options = AudioConnectorOptions(
        session_id='test_session_id',
        token='test_token',
        websocket=AudioConnectorWebSocket(
            uri='test_uri',
            streams=['test_stream_id'],
            headers={'test_header': 'test_value'},
            audio_rate=AudioSampleRate.KHZ_16,
            bidirectional=True,
            subscription_mode=SubscriptionMode.SELECTED,
        ),
    )

    actual = options.model_dump(by_alias=True, exclude_none=True)
    expected = {
        'sessionId': 'test_session_id',
        'token': 'test_token',
        'websocket': {
            'uri': 'test_uri',
            'streams': ['test_stream_id'],
            'headers': {'test_header': 'test_value'},
            'audioRate': 16000,
            'bidirectional': True,
            'subscriptionMode': 'selected',
        },
    }
    assert actual == expected


@pytest.mark.parametrize('subscription_mode', ['selected', 'all', 'none'])
def test_audio_connector_websocket_subscription_mode(subscription_mode):
    websocket = AudioConnectorWebSocket(
        uri='test_uri',
        subscription_mode=subscription_mode,
    )

    actual = websocket.model_dump(by_alias=True, exclude_none=True)

    assert actual['subscriptionMode'].value == subscription_mode


def test_audio_connector_options_model_with_audio_transport():
    options = AudioConnectorOptions(
        session_id='test_session_id',
        token='test_token',
        websocket=AudioConnectorWebSocket(
            uri='test_uri',
            streams=['test_stream_id'],
            headers={'test_header': 'test_value'},
            audio_rate=AudioSampleRate.KHZ_16,
            bidirectional=True,
            audio_transport=AudioTransportConfiguration(
                transport=AudioTransportTransport.JSON,
                encoding=AudioTransportEncoding.BASE64,
                audio_field='audio',
                receive_audio_field='audio',
                static_fields={'foo': 'bar'},
            ),
            subscription_mode=SubscriptionMode.ALL,
        ),
    )

    actual = options.model_dump(by_alias=True, exclude_none=True)
    expected = {
        'sessionId': 'test_session_id',
        'token': 'test_token',
        'websocket': {
            'uri': 'test_uri',
            'streams': ['test_stream_id'],
            'headers': {'test_header': 'test_value'},
            'audioRate': 16000,
            'bidirectional': True,
            'subscriptionMode': 'all',
            'audioTransport': {
                'transport': 'json',
                'encoding': 'base64',
                'audio_field': 'audio',
                'receive_audio_field': 'audio',
                'static_fields': {'foo': 'bar'},
            },
        },
    }
    assert actual == expected


def test_audio_transport_configuration_model_with_json_transport_and_encoding_not_set():
    with pytest.raises(ValidationError) as err:
        config = AudioTransportConfiguration(transport=AudioTransportTransport.JSON)
    assert "encoding must be specified when transport is JSON" in str(err.value)


@responses.activate
def test_start_audio_connector():
    build_response(
        path,
        'POST',
        'https://video.api.vonage.com/v2/project/test_application_id/connect',
        'audio_connector.json',
        200,
    )

    session_id = 'test_session_id'
    options = AudioConnectorOptions(
        session_id=session_id,
        token=video.generate_client_token(
            TokenOptions(session_id=session_id, role=TokenRole.MODERATOR)
        ),
        websocket=AudioConnectorWebSocket(
            uri='wss://example.com/ws',
            audio_rate=AudioSampleRate.KHZ_16,
        ),
    )

    audio_connector = video.start_audio_connector(options)

    assert audio_connector.id == 'b3cd31f4-020e-4ba3-9a2a-12d98b8a184f'
    assert audio_connector.connection_id == '1bf530df-97f4-4437-b6c9-2a66200200c8'
