add_header Content-Security-Policy "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data: https://encrypted-tbn0.gstatic.com https://www.spot.uz; font-src 'self' data:; connect-src 'self' https://encrypted-tbn0.gstatic.com https://www.spot.uz; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'";
add_header X-Content-Type-Options nosniff;
add_header X-Frame-Options DENY;
add_header Referrer-Policy no-referrer;
add_header Permissions-Policy "camera=(), microphone=(), geolocation=()";
add_header Strict-Transport-Security "max-age=31536000";
