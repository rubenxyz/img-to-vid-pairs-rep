"""Constants for profile dictionary keys."""


class ProfileKeys:
    """Constants for profile dictionary keys to prevent typos and improve IDE autocomplete."""

    # Duration configuration keys
    DURATION_PARAM_NAME = 'duration_param_name'
    DURATION_TYPE = 'duration_type'
    DURATION_CONFIG = 'duration_config'
    FPS = 'fps'
    DURATION_MIN = 'duration_min'
    DURATION_MAX = 'duration_max'

    # Model keys
    MODEL_ID = 'model_id'
    NAME = 'name'

    # Parameter keys
    PARAMETERS = 'parameters'

    # Pricing keys
    PRICING = 'pricing'
    COST_PER_SECOND = 'cost_per_second'
    COST_PER_FRAME = 'cost_per_frame'

    # Image parameter keys
    START_IMAGE_PARAM = 'start_image_url_param'
    END_IMAGE_PARAM = 'end_image_url_param'

    # Optional keys
    PROMPT_SUFFIX = 'prompt_suffix'


class DurationType:
    """Constants for duration type values."""
    FRAMES = 'frames'
    SECONDS = 'seconds'
