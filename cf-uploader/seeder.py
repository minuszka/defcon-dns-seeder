import logging
import sys

import config
import cf
import errors
import parser
import os

MAX_SEEDS = 25

logger = logging.getLogger(__name__)


def seed_candidates_from_config(configuration):
    def setting(key, default=None):
        value = configuration.get(key)
        return value.strip().strip('"') if value is not None else default

    # A publication override may tighten the crawler's floor, never lower it.
    minimum = setting('min_peer_proto_version') or setting('protocol_version')
    return parser.read_seed_dump(
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), setting('cf_seed_dump')),
        setting('wallet_port'),
        required_subversion=setting('required_subversion'),
        max_blocks_behind=setting('max_blocks_behind'),
        min_proto_version=max(int(minimum), int(setting('publish_min_proto_version') or 0)),
        max_seed_age=setting('max_seed_age'),
        require_node_network=setting('require_node_network'),
        min_client_version=setting('min_client_version'),
        min_block_height=setting('min_block_height', '0'),
        require_reference=bool(setting('explorer_url') or setting('second_explorer_url')),
    )


def main():
    configuration = config.read_local_config()
    logging.basicConfig(stream=sys.stdout, level=logging.INFO)
    try:
        seed_candidates = seed_candidates_from_config(configuration)
    except (errors.SeedsNotFound, ValueError, OSError) as exc:
        logger.error("Leaving DNS unchanged. %s", exc)
        sys.exit(1)

    cloudflare = cf.CloudflareSeeder.from_configuration(configuration)
    current_seeds = cloudflare.get_seeds()

    logger.debug("Detected current seeds in cloudflare: {}".format(current_seeds))

    # Remove stale seeds (not in our candidate list
    stale_current_seeds = [seed for seed in current_seeds if seed not in seed_candidates]
    if stale_current_seeds:
        cloudflare.delete_seeds(stale_current_seeds)
        current_good_seeds = [seed for seed in current_seeds if seed not in stale_current_seeds]
    else:
        current_good_seeds = current_seeds

    # Prune
    if len(current_good_seeds) >= MAX_SEEDS:
        deleting = [seed for seed in current_good_seeds if seed not in seed_candidates]
        if deleting:
            cloudflare.delete_seeds(deleting)
            current_good_seeds = [seed for seed in current_good_seeds if seed not in deleting]

    # Grow
    shortfall = MAX_SEEDS - len(current_good_seeds)
    to_add = []
    for seed in seed_candidates:
        if len(to_add) >= shortfall:
            break
        if seed not in current_good_seeds:
            to_add.append(seed)

    if len(to_add):
        cloudflare.set_seeds(to_add)


if __name__ == "__main__":
    main()
