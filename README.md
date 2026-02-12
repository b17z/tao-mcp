# bittensor-mcp

RAG-powered MCP server for Bittensor protocol specs, SDK, and subnet development.

## Installation

```bash
pip install -e ".[dev]"
```

## Quick Start

```bash
# Full build (download + index)
bittensor-mcp build

# Search
bittensor-mcp search "validator staking"

# Check status
bittensor-mcp status
```

## MCP Tools

| Tool | Purpose |
|------|---------|
| `bt_search` | Unified search across all Bittensor content |
| `bt_search_pallets` | Search subtensor Rust pallets |
| `bt_search_sdk` | Search Python SDK code |
| `bt_search_bits` | Search BITs (improvement proposals) |
| `bt_search_docs` | Search developer documentation |
| `bt_list_subnets` | List notable subnets |
| `bt_expert_guidance` | Curated expert knowledge |
| `bt_get_index_stats` | Index statistics |
| `bt_health` | Health check |

## Indexed Repositories

| Repo | Language | Content |
|------|----------|---------|
| [opentensor/subtensor](https://github.com/opentensor/subtensor) | Rust | Blockchain pallets, consensus |
| [opentensor/bittensor](https://github.com/opentensor/bittensor) | Python | SDK for miners/validators |
| [opentensor/bits](https://github.com/opentensor/bits) | Markdown | Improvement proposals |
| [latent-to/developer-docs](https://github.com/latent-to/developer-docs) | Markdown | Developer documentation |
| [opentensor/bittensor-subnet-template](https://github.com/opentensor/bittensor-subnet-template) | Python | Subnet boilerplate |

## Expert Guidance Topics

- `subnets` - Subnet architecture and economics
- `yuma_consensus` - Consensus mechanism
- `tao` - Token economics
- `validators` - Validator development
- `miners` - Miner development
- `synapses` - Request/response protocol
- `subtensor` - Blockchain infrastructure
- `keys` - Wallet/key management
- `root_network` - Governance (subnet 0)
- `delegation` - Staking and delegation

## Data Location

```
~/.bittensor-mcp/
├── subtensor/          # Cloned subtensor repo
├── bittensor/          # Cloned SDK repo
├── bits/               # Cloned BITs repo
├── developer-docs/     # Cloned docs repo
├── subnet-template/    # Cloned template repo
└── lancedb/            # Vector index
```

## Running as MCP Server

```bash
bt-mcp
```

Add to Claude Code MCP configuration:

```json
{
  "mcpServers": {
    "bittensor": {
      "command": "bt-mcp"
    }
  }
}
```
