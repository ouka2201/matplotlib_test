from contextlib import contextmanager
from dataclasses import dataclass
import tableauserverclient as TSC


@dataclass(frozen=True)
class TableauConfig:
    server_url: str
    username: str
    password: str
    # pat_token_name: str
    # pat_token: str
    cnkarte_token_name: str
    cnkarte_token: str
    electric_token_name: str
    electric_token: str
    tableau_ca_path: str
    site_name: str = ""
    api_version: str = "3.21"
    
class TableauClient:
    def __init__(self, batch_name, config: TableauConfig):
        self._config = config
        self._server = TSC.Server(config.server_url)
        self._server.version = config.api_version
        pat_token_name = config.electric_token_name
        pat_token = config.electric_token
        if batch_name == "cn-karte-batch":
            pat_token_name = config.cnkarte_token_name
            pat_token = config.cnkarte_token

        self._auth = TSC.PersonalAccessTokenAuth(
            token_name = pat_token_name,
            personal_access_token = pat_token,
            site_id = config.site_name
        )
        self._server.add_http_options({
            "verify": config.tableau_ca_path
            # "verify": "/etc/tableau-ca/TEPCOROOTCA-4.cer"
        })
        
        # self._auth = TSC.TableauAuth(
        #     config.username,
        #     config.password,
        #     config.site_name,
        # )

    @contextmanager
    def signed_in(self):
        with self._server.auth.sign_in(self._auth):
            yield self._server
