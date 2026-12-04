import tableauserverclient as TSC

from cndx_corp_batch.common.context import BatchContext
# from cndx_corp_batch.common.tableau import TableauConfig
from cndx_corp_batch.jobs.base import BaseJob


class SigninPatJob(BaseJob):
    def __init__(self, context: BatchContext):
        super().__init__(context)
        self.context = context

    def execute(self):
        logger = self.logger
        config = self.context.config.tableau

        server = TSC.Server(config.server_url)
        server.version = config.api_version
        server.add_http_options({
            "verify": config.tableau_ca_path
        })

        auths = [
            (
                "cnkarte",
                TSC.PersonalAccessTokenAuth(
                    token_name=config.cnkarte_token_name,
                    personal_access_token=config.cnkarte_token,
                    site_id=config.site_name
                )
            ),
            (
                "electric",
                TSC.PersonalAccessTokenAuth(
                    token_name=config.electric_token_name,
                    personal_access_token=config.electric_token,
                    site_id=config.site_name
                )
            ),
        ]

        for name, auth in auths:
            with server.auth.sign_in(auth):
                logger.info("%s sign in成功。", name)
            logger.info("%s sign out完了。", name)
