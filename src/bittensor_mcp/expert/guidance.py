"""Expert guidance system for Bittensor.

Curated knowledge about Bittensor that goes beyond the raw specs,
including subnet development patterns, validator/miner strategies,
and TAO economics.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class GuidanceEntry:
    """A curated guidance entry."""

    topic: str
    summary: str
    key_points: list[str]
    gotchas: list[str]
    references: list[str]


GUIDANCE_DB: dict[str, GuidanceEntry] = {
    # ===================
    # Core Concepts
    # ===================
    "subnets": GuidanceEntry(
        topic="Subnets (Subnetworks)",
        summary="Decentralized markets for digital commodities running on Bittensor.",
        key_points=[
            "Each subnet is an independent market for a specific commodity (AI, storage, etc.)",
            "Subnets have their own incentive mechanism defined by validators",
            "Miners compete to provide the best commodity, validators score them",
            "TAO emissions flow to subnets based on their 'weight' set by root network",
            "Subnet 0 is the root network - it governs emission distribution",
            "Anyone can create a subnet by locking TAO (cost varies by demand)",
            "Subnets identified by netuid (network unique identifier)",
        ],
        gotchas=[
            "Subnet registration cost is dynamic - increases with demand",
            "New subnets start with 0 emissions until root network assigns weight",
            "Subnet owner can set hyperparameters but cannot directly control emissions",
            "Validators in subnet must also validate in root network to influence weights",
            "Immunity period protects new miners from deregistration",
        ],
        references=[
            "docs.bittensor.com - Subnets",
            "opentensor/subtensor - pallets/subtensor",
            "opentensor/bittensor-subnet-template",
        ],
    ),
    "yuma_consensus": GuidanceEntry(
        topic="Yuma Consensus",
        summary="Bittensor's consensus mechanism for scoring miners and distributing rewards.",
        key_points=[
            "Validators set 'weights' on miners based on performance",
            "Weights are aggregated across all validators stake-weighted",
            "Consensus weights determine miner TAO emissions",
            "Validators earn dividends from the miners they correctly identify as valuable",
            "Designed to be resistant to collusion and gaming",
            "Runs on-chain in subtensor for transparency",
        ],
        gotchas=[
            "Weight setting has rate limits to prevent spam",
            "Validators must maintain stake above minimum to set weights",
            "Consensus can be gamed if validators collude (threshold attacks)",
            "Weight normalization means relative ranking matters, not absolute scores",
            "Validators who set accurate weights earn more than those who copy",
        ],
        references=[
            "bittensor.com/whitepaper - Yuma Consensus",
            "opentensor/subtensor - pallets/subtensor/src/epoch.rs",
        ],
    ),
    "tao": GuidanceEntry(
        topic="TAO Token Economics",
        summary="Native token of Bittensor network used for staking, registration, and rewards.",
        key_points=[
            "Total supply: 21 million TAO (like Bitcoin)",
            "Block time: ~12 seconds",
            "Halving schedule similar to Bitcoin",
            "Emissions split: 41% validators, 41% miners, 18% subnet owners",
            "Staking TAO on validators to earn dividends",
            "Registration requires burning/locking TAO",
            "Recycled registration fees go to subnet owners",
        ],
        gotchas=[
            "TAO is deflationary after all emissions complete",
            "Staking has unbonding period (coldkey swap takes 5 days)",
            "Registration cost varies by subnet demand",
            "Validator stake affects weight-setting power",
            "Minimum stake required to avoid deregistration",
        ],
        references=[
            "docs.bittensor.com - TAO",
            "bittensor.com/whitepaper",
        ],
    ),
    # ===================
    # Development
    # ===================
    "validators": GuidanceEntry(
        topic="Validator Development",
        summary="Validators score miners and set weights to direct TAO emissions.",
        key_points=[
            "Validators run forward() to query miners and score responses",
            "Must implement reward() function to calculate miner scores",
            "Set weights on-chain via subtensor.set_weights()",
            "Stake TAO to increase weight-setting influence",
            "Can run on multiple subnets simultaneously",
            "Need to sync with network and maintain uptime",
        ],
        gotchas=[
            "Weight updates have rate limits (weights_rate_limit)",
            "Must set weights regularly or lose influence",
            "Validators can be deregistered if stake falls below minimum",
            "Reward functions should be deterministic and verifiable",
            "Copying other validators' weights is detectable and penalized",
            "Validators earn from miners they correctly identify as valuable",
        ],
        references=[
            "opentensor/bittensor-subnet-template - neurons/validator.py",
            "docs.bittensor.com - Validators",
        ],
    ),
    "miners": GuidanceEntry(
        topic="Miner Development",
        summary="Miners provide commodities (AI inference, storage, etc.) to earn TAO.",
        key_points=[
            "Miners implement forward() to respond to validator queries",
            "Synapse classes define the request/response protocol",
            "Priority based on stake of requesting validator",
            "Blacklist function to filter malicious requests",
            "Can run on multiple subnets with different capabilities",
            "Compete on quality, speed, and reliability",
        ],
        gotchas=[
            "Miners can be deregistered if not responsive",
            "Response time matters - slow miners get lower scores",
            "Must handle concurrent requests efficiently",
            "Hardware requirements vary significantly by subnet",
            "New miners have immunity period before scoring",
            "Miner identity tied to hotkey - protect your keys",
        ],
        references=[
            "opentensor/bittensor-subnet-template - neurons/miner.py",
            "docs.bittensor.com - Miners",
        ],
    ),
    "synapses": GuidanceEntry(
        topic="Synapse Protocol",
        summary="Typed request/response objects for miner-validator communication.",
        key_points=[
            "Synapses are Pydantic models with dendrite/axon metadata",
            "Define inputs (from validator) and outputs (from miner)",
            "Serialized over HTTP between nodes",
            "Include timing, status, and routing information",
            "Custom synapses define subnet-specific protocols",
            "Base Synapse class handles networking boilerplate",
        ],
        gotchas=[
            "Synapses must be serializable (no complex objects)",
            "Large payloads affect latency and scoring",
            "Version your synapses for backwards compatibility",
            "Timeout handling is automatic but configurable",
            "Failed synapses return with error status, not exception",
        ],
        references=[
            "opentensor/bittensor - bittensor/synapse.py",
            "opentensor/bittensor-subnet-template - template/protocol.py",
        ],
    ),
    # ===================
    # Infrastructure
    # ===================
    "subtensor": GuidanceEntry(
        topic="Subtensor Blockchain",
        summary="Substrate-based blockchain that runs Bittensor consensus and TAO transfers.",
        key_points=[
            "Built on Substrate (same framework as Polkadot)",
            "Key pallets: subtensor (consensus), balances (TAO), registry (subnets)",
            "Finality via GRANDPA consensus",
            "RPC endpoints for querying state and submitting extrinsics",
            "Archive nodes store full history",
            "Lite nodes sufficient for most operations",
        ],
        gotchas=[
            "Chain can be congested during high activity",
            "Extrinsics have weight limits (computation bounds)",
            "Storage rent may apply in future versions",
            "Running a node requires significant disk space",
            "Testnet (nobunaga) for development, mainnet (finney) for production",
        ],
        references=[
            "opentensor/subtensor",
            "docs.bittensor.com - Subtensor",
        ],
    ),
    "keys": GuidanceEntry(
        topic="Wallet and Key Management",
        summary="Bittensor uses hotkey/coldkey pairs for identity and security.",
        key_points=[
            "Coldkey: high-security key for staking, transfers (keep offline)",
            "Hotkey: operational key for mining/validating (used daily)",
            "Hotkeys registered on-chain, linked to coldkey",
            "One coldkey can have multiple hotkeys",
            "Wallet stored in ~/.bittensor/wallets/",
            "Can use hardware wallets for coldkeys",
        ],
        gotchas=[
            "Losing coldkey = losing all TAO (no recovery)",
            "Hotkey compromise = deregistration + lost emissions (not stake)",
            "Coldkey swap takes 5 days (security feature)",
            "Never share mnemonics or private keys",
            "Backup both coldkey and hotkey separately",
            "Use different passwords for cold and hot keys",
        ],
        references=[
            "docs.bittensor.com - Wallets",
            "opentensor/bittensor - bittensor/wallet.py",
        ],
    ),
    # ===================
    # Advanced Topics
    # ===================
    "root_network": GuidanceEntry(
        topic="Root Network (Subnet 0)",
        summary="Governance layer that controls TAO emission distribution to subnets.",
        key_points=[
            "Root network validators set weights on subnets (not miners)",
            "Weights determine what percentage of emissions each subnet receives",
            "Only top 64 validators by stake can participate",
            "Senators (top validators) can veto proposals",
            "Root network emissions go to its validators",
            "Critical for new subnet adoption - need root weight to get emissions",
        ],
        gotchas=[
            "Getting root network weight is competitive",
            "New subnets often lobby root validators for support",
            "Root validators should evaluate subnet utility objectively",
            "Gaming root network weights is a known attack vector",
            "Subnet 0 has different rules than other subnets",
        ],
        references=[
            "docs.bittensor.com - Root Network",
            "opentensor/subtensor - pallets/subtensor/src/root.rs",
        ],
    ),
    "delegation": GuidanceEntry(
        topic="Staking and Delegation",
        summary="TAO holders can delegate stake to validators to earn dividends.",
        key_points=[
            "Delegate stake to validators without running a node",
            "Earn proportional share of validator's dividends",
            "Validators set take rate (their cut of dividends)",
            "Stake can be moved between validators (with unbonding)",
            "Higher stake = more influence in consensus",
            "Nominator pools aggregate small stakes",
        ],
        gotchas=[
            "Delegation is not risk-free - validator performance matters",
            "Unbonding period means stake isn't immediately liquid",
            "Validator take rate can change (check before delegating)",
            "Slashing not currently implemented but may be added",
            "APY varies by validator performance and subnet emissions",
        ],
        references=[
            "docs.bittensor.com - Delegation",
            "opentensor/subtensor - pallets/subtensor/src/staking.rs",
        ],
    ),
    # ===================
    # Infrastructure Economics
    # ===================
    "node_requirements": GuidanceEntry(
        topic="Node Hardware Requirements",
        summary="Hardware and infrastructure costs for running Bittensor nodes.",
        key_points=[
            "Subtensor node: 4+ cores, 16GB RAM, 500GB SSD (archive: 2TB+)",
            "Validator: CPU-bound for weight calculations, moderate RAM",
            "Miner: varies HUGELY by subnet - from CPU-only to multi-GPU",
            "AI subnets (1, 4, 5, 9): typically require A100/H100 GPUs",
            "Non-AI subnets: often runnable on standard VPS ($50-200/mo)",
            "Bandwidth: 100Mbps+ recommended for validators",
            "Latency matters: closer to other nodes = faster scoring",
        ],
        gotchas=[
            "GPU miners compete on inference speed - better hardware = higher scores",
            "Cloud GPU costs can exceed TAO earnings on competitive subnets",
            "Bare metal often more cost-effective than cloud for long-term",
            "Some subnets have specific hardware requirements (TPUs, specific GPU models)",
            "Running multiple miners on one machine possible but risky (resource contention)",
            "Electricity costs significant for GPU mining",
            "Unlike Polkadot, Bittensor rewards quality not just uptime",
        ],
        references=[
            "docs.bittensor.com - Hardware Requirements",
            "opentensor/subtensor - Running a Node",
        ],
    ),
    "staking_economics": GuidanceEntry(
        topic="Staking Economics and Node Count",
        summary="How staking and node count affect returns - differs from Polkadot model.",
        key_points=[
            "Bittensor does NOT optimize for more nodes like Polkadot",
            "Rewards based on QUALITY of work, not just participation",
            "Validators: more stake = more weight-setting power = more influence",
            "Miners: no minimum stake, but registration costs TAO",
            "Each subnet has limited slots (typically 256 miners, 64 validators)",
            "Deregistration if you fall below performance threshold",
            "Higher stake validators' scores count more in Yuma consensus",
        ],
        gotchas=[
            "Polkadot: equal rewards per validator (favors many small nodes)",
            "Bittensor: rewards proportional to stake AND performance",
            "Running more nodes doesn't linearly increase rewards",
            "Quality > Quantity - one good miner beats 10 mediocre ones",
            "Validator consolidation happening - whales dominate root network",
            "Small validators struggle to compete in high-stake subnets",
            "Best strategy: specialize in fewer subnets with better hardware",
        ],
        references=[
            "bittensor.com/whitepaper - Incentive Mechanism",
            "opentensor/subtensor - pallets/subtensor/src/staking.rs",
        ],
    ),
    "infrastructure_costs": GuidanceEntry(
        topic="Infrastructure Cost Analysis",
        summary="Cost breakdown for running Bittensor infrastructure.",
        key_points=[
            "Subtensor full node: ~$100-200/mo (VPS) or ~$50/mo (bare metal amortized)",
            "Lite node: ~$20-50/mo sufficient for most operations",
            "Validator-only: $100-300/mo depending on subnets",
            "GPU miner (mid-tier A10): $500-1000/mo cloud, ~$200/mo bare metal",
            "GPU miner (high-end H100): $2000-4000/mo cloud",
            "Multi-subnet operation: significant cost multiplication",
            "Registration: 0.1-10+ TAO per registration depending on subnet demand",
        ],
        gotchas=[
            "Cloud providers: Lambda Labs, RunPod, Vast.ai common for GPU",
            "AWS/GCP expensive for long-term GPU workloads",
            "Colocation can cut costs 50-70% vs cloud for steady workloads",
            "Factor in: bandwidth, IP costs, cooling (bare metal)",
            "Some subnets profitable on CPU-only (~$50/mo) - research before investing",
            "Registration costs are sunk - lost if deregistered",
            "ROI varies wildly by subnet - simulate before deploying",
        ],
        references=[
            "docs.bittensor.com - Getting Started",
            "Community resources on subnet profitability",
        ],
    ),
    "subnet_profitability": GuidanceEntry(
        topic="Subnet Profitability Analysis",
        summary="How to evaluate subnet economics before investing.",
        key_points=[
            "Check taostats.io for current emissions per subnet",
            "Calculate: daily emissions * your expected rank / hardware cost",
            "Factor registration cost amortized over expected runtime",
            "Consider competition: more miners = lower individual rewards",
            "Root network weight determines total subnet emissions",
            "New subnets: high risk (may never get emissions), high reward potential",
            "Established subnets: more predictable but more competitive",
        ],
        gotchas=[
            "Emissions can change rapidly if root network rebalances",
            "Top miners take disproportionate share (power law distribution)",
            "Hardware edge decays as others upgrade",
            "Subnet can become unprofitable overnight if big player enters",
            "Immunity period protects new entrants but doesn't guarantee earnings",
            "Some subnets are 'pay to play' - need specific expensive hardware",
            "Community intel valuable - join subnet Discord before committing",
        ],
        references=[
            "taostats.io - Network Statistics",
            "docs.bittensor.com - Subnet Economics",
        ],
    ),
}


def get_expert_guidance(topic: str) -> GuidanceEntry | None:
    """Get expert guidance for a topic."""
    topic_lower = topic.lower().replace("-", "_").replace(" ", "_")

    # Exact match
    if topic_lower in GUIDANCE_DB:
        return GUIDANCE_DB[topic_lower]

    # Partial match
    for key, entry in GUIDANCE_DB.items():
        if topic_lower in key or key in topic_lower:
            return entry
        if topic_lower in entry.summary.lower():
            return entry

    return None


def list_guidance_topics() -> list[str]:
    """List all available guidance topics."""
    return list(GUIDANCE_DB.keys())
