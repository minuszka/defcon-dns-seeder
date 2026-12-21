# DNS Seeder Setup Guide

## Upgrading to DeFCoN v23.1.1

Build the new crawler and update the Python uploader together. Run `make test` with the build
dependencies and Python Requests installed. Keep the existing `settings.conf`, seed addresses,
Cloudflare token and database. Merge these mainnet settings into the local file. Upgrading the
binary alone leaves the old configuration in place.

```ini
protocol_version="70243"
min_peer_proto_version="70243"
publish_min_proto_version="70243"
min_client_version="23.1.1"
min_block_height="191232"
required_subversion="/DeFCoN:"
explorer_url="https://deftrack.xyz/api/network"
explorer_requery_seconds="150"
max_blocks_behind=6
```

Restart the crawler. Before resuming uploads, check the first line of the new `dnsseed.dump` for
a usable `reference_height` and verify that the rows marked good match the rules below.
The first dump normally takes about 100 seconds. A configured explorer requires a valid reference
at dump time. Missing, invalid or pre-activation references and empty eligible sets stop the
uploader before it contacts Cloudflare. The existing DNS records stay in place.

The crawler uses the latest explorer reading for both the default dump and local DNS. During an
explorer outage the crawler continues checking peers against the static floors. Diagnostic
`--dumpall` includes rejected peers with `good=0`. Consumers of that file should read only rows
with `good=1`. The client and height fields are self-reported and do not verify a block hash.

## New installations

The process of setting up a DNS seeder for use with a blockchain network includes two main components:

1. DNS setup: This can be done using one of two methods: The original [Local DNS Server Setup](#local-dns-server-setup) method or the newer [Cloudflare Setup](#cloudflare-setup) method.
2. Application configuration: This involves searching through the source code for the target blockchain project you wish to run a DNS seeder for and plugging the correct values into a config file.

**NOTE:** If you would just like to crawl a particular blockchain network to get a list of all connectable nodes, you can skip the whole DNS Setup and need for purchasing a domain name and just configure the seeder app by following the [Seeder App Configuration](#seeder-app-configuration) section only.

## Table of Contents

- [Local DNS Server Setup](#local-dns-server-setup)
- [Cloudflare Setup](#cloudflare-setup)
- [Seeder App Configuration](#seeder-app-configuration)
- [Tips & Troubleshooting](#tips--troubleshooting)

## Local DNS Server Setup

In this section you will learn how to create a basic DNS server using the DNS seeder app which listens for DNS requests and serves results based on the IP addresses that have been crawled on your blockchain network. The steps provided make use of a domain name purchased from https://namecheap.com which is just a sample of one of the many domain registrars that could be used to do this set up. You can alternatively skip this section and set up your DNS seeder using a free Cloudflare account by following the instructions in the [Cloudflare Setup](#cloudflare-setup) section.

#### Prerequisites

1. You will need control of a top-level domain (TLD) that allows administrator access for the purposes of creating additional DNS entries. Any domain registrar should be OK to use. **Ex:** godaddy.com, register.com, hostgator.com, etc.

#### Detailed Local DNS Server Setup Instructions

1. While it may be possible to use an existing domain for this set up, it is recommended to register a new domain name that will be used to run the DNS seeder address. A domain from https://namecheap.com will be used for this example.
2. Log into your domain registrar and navigate to the section where you can manage DNS records for your domain. Locate the button or mechanism to create a new DNS record and click/activate it.
   
   ![](images/DNS-Add-New-Record.jpg)
3. Create a new DNS record using the following settings, and then save the record:

   **Type:** "A" Record<br />
   **Name/Host:** (Any domain prefix can go here as long as you match it to the value from step 4. **Ex:** vps)<br />
   **Value:** (The IP address of the server where your DNS seeder app will be running. **Ex:** 125.128.221.118)<br />
   **TTL:** 24 Hours (86400) (If there is some kind of default option such as 'Automatic', you can select that instead)

   ![](images/DNS-Create-A-Record.jpg)
4. Create another new DNS record using the following settings, and then save the record:

   **Type:** NS Record<br />
   **Name/Host:** (Any domain prefix can go here as long as you match it to the host value used in the [Seeder App Configuration](#seeder-app-configuration) section. **Ex:** dnsseed)<br />
   **Value/Nameserver:** (The fully qualified "A" record that was created in step 3. **Ex:** vps.example.com)<br />
   **TTL:** 24 Hours (86400) (If there is some kind of default option such as 'Automatic', you can select that instead)

   ![](images/DNS-Create-NS-Record.jpg)

   **NOTE:** Do not worry about waiting for these DNS settings to propagate now, as they won't finish propagating until after the DNS seeder app is configured and running. The DNS seeder app will create a lightweight DNS server which will automatically connect the DNS entries together for you.

5. That's it for the Local DNS Server Setup! You can now skip to the [Seeder App Configuration](#seeder-app-configuration) section to finish the application installation.

## Cloudflare Setup

Instead of using the DNS seeder app to run your own DNS server, this section utilizes a free Cloudflare account to host the list of good nodes from your blockchain network. If you have already completed the [Local DNS Server Setup](#local-dns-server-setup) then you can skip this section, as it is only an alternative method to accomplish a similar result.

#### Prerequisites

1. You will need control of a top-level domain (TLD) that allows administrator access for the purposes of creating additional DNS entries and changing default nameservers. Any domain registrar should be OK to use. **Ex:** godaddy.com, register.com, hostgator.com, etc.

#### Detailed Cloudflare Instructions

1. While it may be possible to use an existing domain for this set up, it is recommended to register a new domain name that will be used to run the DNS seeder address. A domain from https://namecheap.com will be used for this example.
2. Navigate to https://dash.cloudflare.com/sign-up to create a new Cloudflare account. Enter your email address, set a new password, and click the "Create Account" button.

   ![](images/Cloudflare-Signup.jpg)
3. Be sure to check your email and click the activation link to unlock your account.

   ![](images/Cloudflare-Verify-Email.jpg)
   ![](images/Cloudflare-Email-Verified.jpg)
4. Continuing with the Cloudflare setup, it will ask you to add a site. Go ahead and enter the base domain name that you have purchased to set up for the seeder (**Ex:** example.com) and click the "Add Site" button.

   ![](images/Cloudflare-Enter-Site.jpg)
5. Choose the free plan, as there really isn't much benefit to choosing a paid plan for DNS seeder use. Click the "Confirm plan" button to continue.

   ![](images/Cloudflare-Plan-Select.jpg)
6. The "Review your DNS records" screen shows your existing DNS setup for your domain and can be skipped for now by clicking the "Continue" button.

   ![](images/Cloudflare-Review-DNS.jpg)
7. The final screen shows basic instructions for changing your existing nameservers over to Cloudflare servers. Be sure to complete the next step below before clicking the "Done, check nameservers" button.

   ![](images/Cloudflare-Change-Nameservers.jpg)
8. Log into your domain registrar website and update the nameservers for your DNS seeder domain (using namecheap.com as a sample registrar in this case - your domain registrar will have a similar but different screen for changing the nameservers).

   ![](images/Update-Nameservers-Namecheap.jpg)
9. After updating your domains nameservers, you can click the "Done, check nameservers" button to return to the Cloudflare dashboard. You will need to wait for 1-48 hours for the propagation of the new nameservers to complete. An email will be sent to you from Cloudflare once they notice it is activated on their end, and you can also see a success msg in the Cloudflare dashboard once propagation has finished as well.

   ![](images/Cloudflare-Status-Active-Email.jpg)
   ![](images/Cloudflare-Protection-Active.jpg)
10. That's it for the Cloudflare Setup! You can now move to the [Seeder App Configuration](#seeder-app-configuration) section to finish the application installation.   

## Seeder App Configuration

This section must be completed on a computer running the Linux operating system. Instructions for Debian/Ubuntu are provided below, but other Linux distros should be possible as long as boost and ssl are installed.

#### Prerequisites

1. If you are going to be linking the DNS seeder app to a DNS entry, you must have already purchased a domain name and created the necessary DNS entries as described above.
2. A Debian/Ubuntu server to host the DNS seeder app.
3. If you are using the [Local DNS Server Setup](#local-dns-server-setup) then you must either run the seeder app with root privileges, or else there will be an extra step to redirect the internal port number.

#### Detailed Seeder App Instructions

1. Install the dependencies for the DNS seeder app by running the following cmd in the terminal:

   `sudo apt-get install build-essential libboost-all-dev libssl-dev libcurl4-openssl-dev libconfig++-dev`
   
2. **ONLY COMPLETE THIS STEP IF YOU ARE SETTING UP THE SEEDER FOR USE WITH CLOUDFLARE, OTHERWISE YOU MAY SKIP THIS STEP.**<br /><br />
   The uploader uses Python 3 and Requests.

```
sudo apt-get install python3 python3-requests
```   
   
3. Download the latest copy of the DeFCoN DNS seeder by running the following cmd in the terminal:

   `git clone https://github.com/minuszka/defcon-dns-seeder.git`
4. Navigate to the newly downloaded DNS seeder app directory by running the following cmd in the terminal:

   `cd defcon-dns-seeder`
5. Create a default configuration file by running the following cmd in the terminal:

   `cp ./settings.conf.template ./settings.conf`
6. Open the configuration file using the nano editor by running the following cmd in the terminal:

   `nano settings.conf`
7. Using the arrow keys on the keyboard to move around, fill in all the necessary values in the configuration file and press CTRL+X, then Y (for yes to save) and then ENTER to save the changes to the config. **NOTE:** All config values must be surrounded by double-quotes or else the configuration will be deemed invalid.

##### Extra details about each specific config settings:

- **protocol_version (Required):** The protocol announced by the crawler. DeFCoN v23.1.1 speaks 70243.
- **init_proto_version (Required):** This is the protocol version that should be used as a starting value to communicate with nodes on the blockchain. **Ex:** 209. Typically you can find the init protocol version in your coins `version.h` file.
- **min_peer_proto_version (Optional):** The minimum protocol allowed by the crawler. Defaults to `protocol_version`. DeFCoN mainnet uses 70243 for the seeder.
- **min_client_version (Optional)** enables numeric comparison of the three version components in a DeFCoN user agent. Set it to `"23.1.1"` to exclude v23.1.0, which also advertises 70243. Optional client comments are accepted. Omitting the setting disables the check.
- **min_block_height (Optional)** sets an inclusive, independent height floor. The mainnet template uses `"191232"`. Omitting the setting defaults to zero.
- **outdated_peer_retry_seconds (Optional):** Retry delay for an outdated peer when dropped. Default 3600 seconds, minimum 60.
- **caddr_time_version (Required):** This is the nTime value that is used to serialize CAddress data for the blockchain. **Ex:** 31402. Typically you can find the `caddr_time_version` in your coins `version.h` file.
- **pchMessageStart_0 (Required):** The first byte of the "magic bytes" that are unique to the blockchain you are configuring. Must be prefixed with 0x followed by the two digits to make up the full byte. **Ex:** 0x11. Typically you can find the 4 pchMessageStart values in your coins `main.cpp` or `chainparams.cpp` file.
- **pchMessageStart_1 (Required):** The second byte of the "magic bytes" that are unique to the blockchain you are configuring. Must be prefixed with 0x followed by the two digits to make up the full byte. **Ex:** 0x22. Typically you can find the 4 pchMessageStart values in your coins `main.cpp` or `chainparams.cpp` file.
- **pchMessageStart_2 (Required):** The third byte of the "magic bytes" that are unique to the blockchain you are configuring. Must be prefixed with 0x followed by the two digits to make up the full byte. **Ex:** 0x33. Typically you can find the 4 pchMessageStart values in your coins `main.cpp` or `chainparams.cpp` file.
- **pchMessageStart_3 (Required):** The fourth byte of the "magic bytes" that are unique to the blockchain you are configuring. Must be prefixed with 0x followed by the two digits to make up the full byte. **Ex:** 0x44. Typically you can find the 4 pchMessageStart values in your coins `main.cpp` or `chainparams.cpp` file.
- **wallet_port (Required):** The main port # that is used to connect to the wallets in your blockchain. **Ex:** 12345. This is **NOT** the rpc port #.
- **explorer_url (Optional):** Use a plain decimal height or a DefTrack JSON response with `success=true` and `data.blockHeight`. The template uses the HTTPS network endpoint. Leave both URLs empty for static mode.
- **second_explorer_url (Optional):** An optional backup used if the primary fails, is below the minimum or reports an unchanged height. The crawler uses the higher valid reading.
- **explorer_requery_seconds (Required only if `explorer_url` or `second_explorer_url` is set):** Used in conjunction with the `explorer_url` and `second_explorer_url` parameters. This represents the total amount of time to wait in seconds before re-getting the current block height value from the block explorer api url. Typically it is recommended to set this value to the average amount of seconds that your blockchain takes to find a new block.
- **block_count (Required):** Fallback height used by the crawler when no explorer reading is available. The separate `min_block_height` always applies.
- **seed_1 (Required):** The 1st hardcoded ip address or domain to connect to. Because blockchains are decentralized, providing the address to a single node on the network is required here for gaining access to more peers on the blockchain. This can simply be an IP address of any node on the blockchain network that you are trying to crawl, or it can be the address to another DNS seeder instance that will return multiple node addresses.
- **seed_2 (Optional):** The 2nd hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **seed_3 (Optional):** The 3rd hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **seed_4 (Optional):** The 4th hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **seed_5 (Optional):** The 5th hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **seed_6 (Optional):** The 6th hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **seed_7 (Optional):** The 7th hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **seed_8 (Optional):** The 8th hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **seed_9 (Optional):** The 9th hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **seed_10 (Optional):** The 10th hardcoded ip address or domain to connect to. This is optional because only one seed node address is required to gain access to the whole blockchain.
- **cf_domain (Optional):** The domain name that you want to configure for use with Cloudflare and the DNS seeder app. **Ex:** example.com. This value is only required if you followed the [Cloudflare Setup](#cloudflare-setup).
- **cf_domain_prefix (Optional):** The domain name prefix for the NS record that is configured for use with Cloudflare and the DNS seeder app. **Ex:** dnsseed. This value is only required if you followed the [Cloudflare Setup](#cloudflare-setup).
- **cf_username (Optional):** The username (usually an email address) for the Cloudflare account that is configured for use with the DNS seeder app. **Ex:** email@example.com. This value is only required if you followed the [Cloudflare Setup](#cloudflare-setup).
- **cf_api_key (Optional):** A Cloudflare **API token**, sent as `Authorization: Bearer` by `cf-uploader/cf.py` — not the Global API Key. Create it under My Profile → API Tokens → Create Token → Create Custom Token with exactly two permissions, **Zone → Zone → Read** and **Zone → DNS → Edit**, limited to the one zone in `cf_domain`; restricting it to the seeder host's IP is recommended. Anyone holding it can repoint the seed DNS name, so keep it only in `settings.conf` (which is git-ignored, as are its backups) and rotate it if it is ever exposed. This value is only required if you followed the [Cloudflare Setup](#cloudflare-setup).
- **required_subversion (Optional):** Only nodes whose user agent contains this string are published. **Ex:** `/DeFCoN:`. Applied by the uploader only; the crawler is not affected.
- **max_blocks_behind (Optional):** With an explorer, allow this many blocks on either side of the reference (template 6, default 5). The uploader uses the same reference stored in the dump header. With both URLs empty the uploader compares to the highest eligible peer if this setting is present.
- **max_seed_age (Optional):** Drop nodes whose last successful contact is older than this many seconds. **Ex:** 10800.
- **require_node_network (Optional):** When `1`, publish only nodes that advertise `NODE_NETWORK`.
- **publish_min_proto_version (Optional):** The uploader can raise the crawler protocol minimum further. The template uses 70243.
- **cf_seed_dump (Optional):** The name of the dump file with the list of "good" nodes that the Cloudflare script should look for. For now, this should always be set to `dnsseed.dump`, but may need to be changed in the future for more advanced setups. This value is only required if you followed the [Cloudflare Setup](#cloudflare-setup).

8. Compile the DNS seeder app by running the following cmd in the terminal:

   `make`
9. At this point everything should be ready to run the DNS seeder app. If you followed the [Cloudflare Setup](#cloudflare-setup) or if you would just like to crawl the blockchain network to get a list of all connectable nodes, you can run the DNS seeder app without any arguments like this:

   `./dnsseed`

   If you followed the [Local DNS Server Setup](#local-dns-server-setup) then you must additionally run the app with root privileges, and specify a few extra arguments like this:

   `sudo ./dnsseed -h dnsseed.example.com -n vps.example.com -m test@example.com`

   **dnsseed.example.com (Required):** the NS record that you created in step 4 of the [Local DNS Server Setup](#local-dns-server-setup).<br />
   **vps.example.com (Required):** the "A" record that you created in step 3 of the [Local DNS Server Setup](#local-dns-server-setup).<br />
   **test@example.com (Optional):** the email address that the DNS server will use to report SOA records.

   **NOTE 1:** If using the [Local DNS Server Setup](#local-dns-server-setup) method, port 53 must be open and available to the public internet for this process to work properly. If you are behind a firewall, you will need to open port 53 before your DNS seeder will properly respond to DNS requests. If you are already running another DNS server or some other application is already using port 53, you will need to run this software on another server.
   
   **NOTE 2:** If using the [Local DNS Server Setup](#local-dns-server-setup) method, and you are unable to always run the DNS seeder app with root privileges, you can skip to step 11 for an alternate method that requires root privileges one time only.

<hr />

#### :exclamation: SPECIAL INSTRUCTIONS FOR UBUNTU USERS :exclamation:

All Ubuntu releases starting with 16.10 (first released in October 2016) come installed with [systemd-resolved](https://www.freedesktop.org/software/systemd/man/systemd-resolved.service.html), which effectively prevents the seeder's built-in DNS server from working correctly. This is due to both applications requiring use of port 53, and systemd-resolved takes priority by default. There are a few ways to resolve this issue:

1. :white_check_mark: Force the seeder to bind to a specific IP address by adding the following argument to the terminal cmd: `-a <ip address>`. This is the recommended solution as it doesn't require disabling of any operating system services.

Example:

```
sudo ./dnsseed -h dnsseed.example.com -n vps.example.com -a 123.231.123.231
```

2. :warning: Disable binding of systemd-resolved to port 53 by editing the `/etc/systemd/resolved.conf` file and adding this line to the bottom of the file:

```
DNSStubListener=no
```

Save and reboot, and now systemd-resolved will no longer interfere with the seeder's DNS server.

**NOTE:** This method is only supported by systemd 232 and newer. You can check your version of systemd with the cmd: `systemctl --version`

3. :warning: Completely disable the systemd-resolved service with the following cmds (not recommended as it may cause undesired side-effects if you use the same server for anything other than running the seeder app):

```
sudo systemctl disable systemd-resolved
sudo systemctl stop systemd-resolved
```

<hr />

10. **ONLY COMPLETE THIS STEP IF YOU ARE SETTING UP THE SEEDER FOR USE WITH CLOUDFLARE, OTHERWISE YOU MAY SKIP THIS STEP.**<br /><br />
   An extra step is required for taking the "good" list of nodes from the DNS seeder app and sending it to Cloudflare. To do this manually you can run the following cmd in the terminal:<br /><br />
   `cd /path/to/seeder/cf-uploader && python3 seeder.py`<br /><br />
   Change `/path/to/seeder/` so that it matches the location of where you installed the DNS Seeder app. After running this cmd, if everything went well and is working, you should be able to immediately run the following cmd in a terminal window and see results (Be sure to change `dnsseed.example.com` to your fully qualified NS record):<br /><br />
   `nslookup dnsseed.example.com`<br /><br />
   The IP addresses that are returned from the `nslookup` cmd are coming from your `dnsseed.dump` file, so you can always double-check by cross-referencing some of the IP addresses in both places.<br /><br />
   Once you are sure that everything is working, it is recommended to set up a cron job that will automatically update the seeds list every 30 minutes or so by running the following cmd in a terminal:<br /><br />
   `crontab -e`<br /><br />
   Then add this line to the bottom of the crontab file that opens up (Be sure to change the `/path/to/seeder/` part so it matches the location of where you installed the DNS Seeder app):<br /><br />
   `*/30 * * * * cd /path/to/seeder/cf-uploader && python3 seeder.py`

11. **ONLY COMPLETE THIS STEP IF YOU ARE SETTING UP THE SEEDER USING THE [LOCAL DNS SERVER SETUP](#local-dns-server-setup) METHOD AND DO NOT WANT TO ALWAYS HAVE TO RUN THE SEEDER APP AS THE ROOT USER, OTHERWISE YOU MAY SKIP THIS STEP.**<br /><br />
   Because non-root users cannot access ports below 1024, an extra step is required to allow you to run the DNS server (which must always use port 53) without root privileges. There are two known workaround methods that both require a one-time command be executed as root:

    1. The first method is to use the `setcap` command to change the capabilities of the `dnsseed` binary file to specifically allow the app to bind to a port less than 1024 (this one-time cmd requires root privileges to execute successfully):<br /><br />
   `sudo setcap 'cap_net_bind_service=+ep' /path/to/dnsseed`<br /><br />
   Once the `setcap` command is complete, you can start the seeder app as per normal, without the need for `sudo`:<br /><br />
   `./dnsseed -h dnsseed.example.com -n vps.example.com -m email@example.com`

    2. The second method is to add a redirect entry for port 53 in the iptables firewall system before running the seeder app as a non-root user by running the following cmd in the terminal (this one-time cmd requires root privileges to execute successfully):<br /><br />
   `sudo iptables -t nat -A PREROUTING -p udp --dport 53 -j REDIRECT --to-port 5353`<br /><br />
   Now, when starting the DNS seeder app, you must always specify the redirected port using the `-p` argument:<br /><br />
   `./dnsseed -h dnsseed.example.com -n vps.example.com -m test@example.com -p 5353`<br /><br />
   **NOTE:** The redirected port 5353 must be open and available to the public internet for this process to work properly. If you are behind a firewall, you will need to open port 5353 before your DNS seeder will properly respond to DNS requests.

12. That's it for the Seeder App Configuration! Be sure to read the extra troubleshooting notes below if you have any problems.

## Tips & Troubleshooting

- While running the DNS seeder app, the total "good" nodes vs total nodes will increase as more nodes are found. If after a few minutes your seeder app is still showing `0/x available` then most likely you have a configuration problem and are not properly connected to the chosen blockchain network. Stop the app with CTRL+C and double-check your settings with `nano settings.conf` and try again.
- After running the DNS seeder app for a few minutes, a `dnsseed.dump` file will be created in the same directory as the seeder app. If you open this file using a text editor, you will see a list of all nodes that the seeder app has crawled along with stats about their status, uptime, current block, etc. Only the IP addresses of "good" nodes will be shared back to your DNS server, so be sure to look at the "good" column value (1 = good, 0 = bad). You can always check the `dnsseed.dump` file for an updated look at how many nodes are on your blockchain network and the status of each.
- If everything is working correctly, you can see a list of "good" IP addresses by running the cmd `nslookup dnsseed.example.com` (Replace `dnsseed.example.com` with your NS record). Please keep in mind that these results can be cached, and even after everything is working you may still continue seeing the same invalid results. You can always try testing from multiple computers or else you can use an online service such as https://www.whatsmydns.net/#A/dnsseed.example.com for example.

![](images/whatismydns-Example.jpg)

- If using Ubuntu and you aren't able to get the local DNS server method to return any "good" IP addresses via nslookup, try restarting the seeder and additionally supplying the `-a <ip address>` argument to force the seeder to bind to a specific IP address. Read more: [Special Instructions for Ubuntu Users](#exclamation-special-instructions-for-ubuntu-users-exclamation)
