"""api_client

httpxを用いてAPIリスクエストを行うクライアントを提供する。


"""

from dataclasses import dataclass

import httpx
from httpx import _types
from httpx_retries import Retry, RetryTransport


@dataclass(frozen=True)
class ApiConfig:
    """ApiConfig"""

    server_url: str
    endpoint: str
    username: str
    password: str
    retry_count: int
    retry_interval: int
    verify: bool
    timeout: int


class FixedIntervalRetry(Retry):
    """固定間隔でリトライ

    Attributes:
        Retry (Retry): リトライ
    """

    def backoff_strategy(self) -> float: # pragma: no cover 
        """backoff_strategy

        Returns:
            float: backoff_factor
        """
        return self.backoff_factor


class ApiClient:
    """APIクライアント"""

    def __init__(self, config: ApiConfig):
        """
        Parameters:
            config (ApiConfig):
        """

        self.config: ApiConfig = config

        retry_strategy = FixedIntervalRetry(
            total=config.retry_count,
            allowed_methods=["GET", "POST"],
            status_forcelist=[429, 500, 502, 503, 504],
            max_backoff_wait=config.retry_interval,
            backoff_factor=config.retry_interval,
            backoff_jitter=0,
            respect_retry_after_header=False,
        )
        transport = RetryTransport(
            transport=httpx.HTTPTransport(verify=config.verify), retry=retry_strategy
        )

        auth = None
        if config.username and config.password:
            auth = httpx.BasicAuth(config.username, config.password)

        self.client = httpx.Client(
            transport=transport,
            auth=auth,
            timeout=config.timeout,
        )

    def _request(
        self,
        method: str,
        endpoint: str,
        params: _types.QueryParamTypes = None,
        data: _types.RequestData = None,
        json=None,
        headers: _types.HeaderTypes = None,
    ):
        """リクエスト実行

        Args:
            method (str): メソッド
            endpoint (str): エンドポイント
            params (QueryParamTypes, optional): パラメータ Defaults to None.
            data (RequestData, optional): データ Defaults to None.
            json (Any, optional): JSONデータ Defaults to None.
            headers (HeaderTypes , optional): ヘッダー Defaults to None.

        Raises:
            e: HTTPError

        Returns:
            Any: レスポンスをJSON化したもの
        """
        url = (
            f"{self.config.server_url}{endpoint}"
            if self.config.server_url
            else endpoint
        )

        try:
            # セッション（self.session）を使ってリクエストを送信
            response = self.client.request(
                method=method,
                url=url,
                params=params,
                data=data,
                json=json,
                headers=headers,
                timeout=5.0,
            )

            response.raise_for_status()
            return response.json()

        except httpx.HTTPError as e:
            print(f"API Request Error: {e}")
            raise e

    def get(
        self,
        endpoint: str,
        params: _types.QueryParamTypes = None,
        headers: _types.HeaderTypes = None,
    ):
        """GETリクエスト実行

        Args:
            endpoint (str): エンドポイント
            params (QueryParamTypes, optional): パラメータ Defaults to None.
            headers (HeaderTypes, optional): ヘッダー Defaults to None.

        Returns:
            Any: レスポンスをJSON化したもの
        """
        return self._request("GET", endpoint, params=params, headers=headers)

    def post(
        self,
        endpoint: str,
        json=None,
        data: _types.RequestData = None,
        headers: _types.HeaderTypes = None,
    ): # pragma: no cover 
        """POSTリクエスト実行

        Args:
            endpoint (str): エンドポイント
            json (Any, optional): JSONデータ Defaults to None.
            data (RequestData, optional): データ Defaults to None.
            headers (HeaderTypes, optional): ヘッダー Defaults to None.

        Returns:
            Any: レスポンスをJSON化したもの
        """
        return self._request("POST", endpoint, json=json, data=data, headers=headers)

    def close(self): # pragma: no cover 
        self.client.close()

    def get_all_pages(
        self,
        page_size: int = 10000,
        headers: _types.HeaderTypes = None,
        params: _types.QueryParamTypes = None,
    ) -> list[dict[str, any]]:
        """ページング対応GETリクエスト

        Args:
            endpoint: API エンドポイント
            page_size: 1ページあたりの件数
            headers (HeaderTypes, optional): ヘッダー Defaults to None.
            params（QueryParamTypes、optional）: 追加パラメータ（filters など） Defaults to None.

        Returns:
            ページングをまたがったすべての結果リスト（list[dict[str, any]]）
        """
        all_items = []
        page = 0

        while True:
            # ページングパラメータを追加
            request_params = {"$start_index": page, "$count": page_size}
            if params != None:
                request_params.update(params)
            
            response = self.get(
                endpoint=self.config.endpoint, params=request_params, headers=headers
            )
            elements = response["elements"]

            if not elements:
                break

            all_items.extend(elements)

            # 次ページがあるか確認
            if len(elements) < page_size:
                break

            page += page_size

        return all_items

    def __enter__(self): # pragma: no cover 
        return self

    def __exit__(self, exc_type, exc_value, traceback): # pragma: no cover 
        self.close()
