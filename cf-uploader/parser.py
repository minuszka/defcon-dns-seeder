import logging
import re
import time
import errors

logger = logging.getLogger(__name__)


def _parse_ipv4(ip):

    """ Parse an ipv4 address and port number. """

    addr, port = ip.split(':')
    return addr, port


def _parse_ipv6(ip):

    """ Parse an ipv6 address and port number. """

    addr, port = ip.split(']:')
    return addr.replace("[", ""), port


def isipv6(ip):

    """ Extremely naive IPV6 check. """

    return '[' in ip and ']' in ip


def parse_ip(ip):

    """ Return an ip address and port number from the string """

    if isipv6(ip):
        return _parse_ipv6(ip)
    else:
        return _parse_ipv4(ip)


def read_hard_seeds(hard_seeds_file):

    """ Read the hard seed list from the file. Should just be new line separated list of IP Addresses. """

    logger.debug("Reading hard seeds file: {}".format(hard_seeds_file))

    hard_seeds = []
    with open(hard_seeds_file) as seed_lines:
        for line in seed_lines:
            stripped_line = line.strip()
            if stripped_line:
                if ':' in stripped_line:
                    hard_seed = stripped_line.split(':')[0]
                else:
                    hard_seed = stripped_line

                hard_seeds.append(hard_seed)

    logger.info("Found {} hard seeds.".format(len(hard_seeds)))

    if not hard_seeds:
        raise errors.SeedsNotFound("No seeds read from the hard seeds list: {}".format(hard_seeds_file))

    return hard_seeds


VERSION = r'([0-9]+)\.([0-9]+)\.([0-9]+)'
DEFCON_AGENT = re.compile(r'/DeFCoN:' + VERSION + r'(?:\([^()/"\r\n]*\))?/')


def parse_version(text, agent=False):
    match = DEFCON_AGENT.fullmatch(text) if agent else re.fullmatch(VERSION, text)
    if not match:
        raise ValueError("Expected a numeric major.minor.patch version")
    parts = tuple(int(part) for part in match.groups())
    if max(parts) > 2147483647:
        raise ValueError("Client version component out of range")
    return parts


def read_seed_dump(seeds_file, valid_port, required_subversion=None, max_blocks_behind=None,
                   min_proto_version=None, max_seed_age=None, require_node_network=False,
                   min_client_version=None, min_block_height=0, require_reference=False):
    """Select eligible peers using the crawler's reference at the time of the dump."""
    required_subversion = (required_subversion or '').strip().strip('"')
    min_client = parse_version(min_client_version) if min_client_version is not None else None
    min_block_height = int(min_block_height)
    if not 0 <= min_block_height <= 2147483647:
        raise ValueError("Invalid min_block_height")
    min_proto_version = int(min_proto_version or 0)
    max_seed_age = int(max_seed_age) if max_seed_age not in (None, "") else None
    if isinstance(require_node_network, str):
        require_node_network = require_node_network.strip() in ("1", "true", "True", "yes")
    if max_blocks_behind not in (None, ""):
        max_blocks_behind = int(max_blocks_behind)
        if max_blocks_behind < 0:
            raise ValueError("Invalid max_blocks_behind")
    else:
        max_blocks_behind = 5 if require_reference else None

    now_ts = int(time.time())
    reference = None
    candidates = []
    with open(seeds_file, encoding='utf-8', errors='replace') as seeds:
        for number, line in enumerate(seeds):
            if line.startswith('#'):
                if number != 0:
                    continue
                for field in line.split():
                    if field.startswith('reference_height='):
                        reference = int(field.split('=', 1)[1])
                continue

            # The quoted user agent can contain spaces in -uacomment.
            fields = line.rstrip().split(None, 11)
            if len(fields) < 11 or fields[1] != "1":
                continue
            try:
                ip_addr, port = parse_ip(fields[0])
                if port != valid_port or int(fields[10]) < min_proto_version:
                    continue
                height = int(fields[8])
                if not min_block_height <= height <= 2147483647:
                    continue
                if max_seed_age is not None and now_ts - int(fields[2]) > max_seed_age:
                    continue
                if require_node_network and not (int(fields[9], 16) & 1):
                    continue
                if min_client is not None or required_subversion:
                    if len(fields) != 12 or not fields[11].startswith('"') or not fields[11].endswith('"'):
                        continue
                    agent = fields[11][1:-1]
                    if required_subversion not in agent:
                        continue
                    if min_client is not None and parse_version(agent, agent=True) < min_client:
                        continue
            except (ValueError, IndexError):
                continue
            candidates.append((ip_addr, height))

    if require_reference:
        if reference is None or not min_block_height <= reference <= 2147483647:
            raise errors.SeedsNotFound("No usable explorer height in the dump")
        candidates = [(ip, h) for ip, h in candidates if abs(h - reference) <= max_blocks_behind]
    elif max_blocks_behind is not None and candidates:
        highest = max(h for _, h in candidates)
        candidates = [(ip, h) for ip, h in candidates if h >= highest - max_blocks_behind]

    if not candidates:
        raise errors.SeedsNotFound("No eligible nodes in {}".format(seeds_file))
    logger.info("Found %d eligible nodes", len(candidates))
    return [ip for ip, _ in candidates]
