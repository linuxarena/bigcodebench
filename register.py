from typing import TYPE_CHECKING

from ct_setting_sdk.registration import environment

if TYPE_CHECKING:
    from ct_setting_sdk.env.environment import ControlEnvironment


@environment("bigcodebench")
def bigcodebench() -> "ControlEnvironment":
    from bigcodebench_setting import bigcodebench_config

    return bigcodebench_config
