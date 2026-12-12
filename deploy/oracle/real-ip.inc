# Requests reach nginx from Caddy over the private Docker network: trust that hop only and take the
# client address from X-Forwarded-For, so per-IP limits (login, API) count real visitors.
set_real_ip_from 172.16.0.0/12;
set_real_ip_from 10.0.0.0/8;
set_real_ip_from 192.168.0.0/16;
real_ip_header X-Forwarded-For;
real_ip_recursive on;
