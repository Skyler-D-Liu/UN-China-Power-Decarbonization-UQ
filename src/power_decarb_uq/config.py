"""Experiment-level configuration (LEAP area, scenarios, horizon)."""

import json
import logging
import os

logger = logging.getLogger(__name__)


class ExperimentConfig:
    """Configuration manager for LEAP UQ analysis."""

    DEFAULT_CONFIG = {
        'leap_model_path': 'TEST 24',
        'base_scenario': 'Business as Usual',
        'target_scenarios': ['Business as Usual'],
        'base_year': 2023,
        'first_sim_year': 2024,
        'end_year': 2060,
        'output_dir': './results'
    }

    def __init__(self, config_path: str = None):
        self.config = self.DEFAULT_CONFIG.copy()

        if config_path and os.path.exists(config_path):
            self._load_config(config_path)
            logger.info(f"Loaded configuration from {config_path}")
        else:
            logger.info("Using default configuration")

    def _load_config(self, config_path: str):
        with open(config_path, 'r', encoding='utf-8') as f:
            user_config = json.load(f)
        self.config.update(user_config)

    def __getitem__(self, key):
        return self.config[key]

    def get(self, key, default=None):
        return self.config.get(key, default)
