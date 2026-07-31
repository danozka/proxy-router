# <img width="24px" src="./resources/logo.png"></img> proxy-router
## The developer-friendly proxy solution for complex environments
* [Why proxy-router?](#why-proxy-router)
* [How it works?](#how-it-works)
* [Key features](#key-features)
* [Quick start](#quick-start)
* [Environment variables](#environment-variables)
* [Updating credentials? Just edit one file](#updating-credentials-just-edit-one-file)
* [Contribute & customize](#contribute--customize)

## Why proxy-router?
If you are working in an **environment with multiple proxies**, each with its own authentication method, and you are 
tired of constantly updating credentials across tools, **proxy-router** is your one-stop solution to **simplify 
management**, **eliminate hardcoded secrets**, and **keep your workflows running smoothly from one place**.

- ### The problem
  - **Broken workflows** when proxy passwords rotate (and you forget to update `git`, `npm`, `curl`, etc.)
  - **Hardcoded credentials** in config files (security risk + maintenance nightmare)
  - **Wasted time** manually configuring each tool to use the right proxy

- ### The solution
  - **Centralized credentials** – Update passwords in one place instead of every tool
  - **Automatic routing** – Smart hostname pattern matching (e.g., `*.my-company-domain.com`)
  - **Zero downtime** – Change credentials without restarting tools
  - **Docker-friendly** – Deploy in seconds, works seamlessly in dev environments

## How it works?
1. **Intercepts** requests from any tool (`git`, `npm`, `curl`, etc.)
2. **Match** the hostname against your routing rules
3. **Inject** the correct proxy credentials (no manual auth setup!) 
4. **Route** the request to the right proxy – automatically

<img width="100%" src="./resources/workflow.png"></img>

## Key features
- **Wildcard host matching** – Route `*.internal.com` and `api.external.com` differently
- **Dynamic auth headers** – No more editing `.npmrc` or `.gitconfig` for password changes
- **Lightweight & fast** – Low-latency forwarding with configurable timeouts
- **Docker & CI-ready** – Prebuilt image + compose support

## Quick start
### 1. Configure once, forget forever
Define your credentials, proxies, and routing rules in simple JSON files:

- **Credentials: [auth.json](./resources/auth.json)**
  ```json
  [
    {
        "id": "company-user",
        "username": "company-username",
        "password": "company-password"
      },
      {
        "id": "internet-user",
        "username": "internet-username",
        "password": "internet-password"
      }
  ]
  ```

- **Proxies: [proxy.json](./resources/proxy.json)**
  ```json
  [
    {
      "id": "company-proxy",
      "hostname": "pxy-company.my-company-domain.com",
      "port": 3128,
      "authenticationId": "company-user"
    },
    {
      "id": "external-proxy",
      "hostname": "pxy-external.my-company-domain.com",
      "port": 3128,
      "authenticationId": "company-user"
    },
    {
      "id": "internet-proxy",
      "hostname": "pxy-internet.my-company-domain.com",
      "port": 3128,
      "authenticationId": "internet-user"
    }
  ]
  ```

- **Routing rules: [routing.json](./resources/routing.json)**
  ```json
  [
    {
      "hostnamePattern": "*.my-company-domain.com",
      "proxyId": "company-proxy"
    },
    {
      "hostnamePattern": "*.external-domain.com",
      "proxyId": "external-proxy"
    },
    {
      "hostnamePattern": "pxy-internet.my-company-domain.com",
      "proxyId": "internet-proxy"
    }
  ]
  ```

### 2. Run with Docker
- **Docker Compose**
  ```yaml
  services:
    proxy-router:
      container_name: proxy-router
      image: danozka/proxy-router
      ports:
        - "3128:3128"
      restart: unless-stopped
      volumes:
        - ./secrets/auth.json:/app/secrets/auth.json        # Update path with your auth config
        - ./secrets/routing.json:/app/secrets/routing.json  # Update path with your routing config
        - ./secrets/proxy.json:/app/secrets/proxy.json      # Update path with your proxy config
  ```

- **Docker CLI**
  ```bash
  docker run -d \
    --name proxy-router \
    -p 3128:3128 \
    --restart=unless-stopped \
    -v ./secrets/auth.json:/app/secrets/auth.json \        # Update path with your auth config
    -v ./secrets/routing.json:/app/secrets/routing.json \  # Update path with your routing config
    -v ./secrets/proxy.json:/app/secrets/proxy.json \      # Update path with your proxy config
    danozka/proxy-router
  ```

### 3. Point your tools to proxy-server
- **git**:  
  ```bash
  git config --global http.proxy http://localhost:3128
  ```  
- **npm**:  
  ```bash
  npm config set proxy http://localhost:3128
  ```  
- **curl**:  
  ```bash
  export http_proxy=http://localhost:3128
  ```

## Environment variables
|              **Variable**               |      **Default**       |                            **Description**                            |
|:---------------------------------------:|:----------------------:|:---------------------------------------------------------------------:|
|          `LOGGING_CONFIG_PATH`          |     ./logging.ini      |                Path to the logging configuration file                 |
|         `AUTH_CONFIG_FILE_PATH`         |  ./secrets/auth.json   |             Path to the authentication configuration file             |
|        `PROXY_CONFIG_FILE_PATH`         |  ./secrets/proxy.json  |                Path to the proxies configuration file                 |
|       `ROUTING_CONFIG_FILE_PATH`        | ./secrets/routing.json |             Path to the routing rules configuration file              |
|    `PROXY_SERVER_BUFFER_SIZE_BYTES`     |          4096          |         Buffer size in bytes of each streaming request reader         |
|           `PROXY_SERVER_HOST`           |        0.0.0.0         |               Hostname that the proxy will be bound to                |
|           `PROXY_SERVER_PORT`           |          3128          |                  Port that the proxy will listen to                   |
|     `PROXY_SERVER_TIMEOUT_SECONDS`      |          60.0          |            Time in seconds to shutdown unused connections             |
|       `PROXY_SERVER_MAX_RETRIES`        |           3            |       Max retries to establish connection with the target proxy       |
| `PROXY_SERVER_RETRY_BASE_DELAY_SECONDS` |          0.1           | Base time in seconds for the exponential proxy connection retry logic |

## Updating credentials? Just edit one file
**No restarts. No tool reconfigurations.**

Change [auth.json](./resources/auth.json), and **proxy-router** handles the rest.

## Contribute & customize
PRs welcome! Licensed under [MIT](./LICENSE).
