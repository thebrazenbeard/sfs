"""Bind current workspace projections to explicit external custody. Trusted callers only."""
from dataclasses import dataclass
from sfs.snapshot import Snapshot
from sfs.manifest import encode
from sfs.registry import Conflict, RegistryStamp, BatchReceipt
from research.portable_workspace.workspace import CatalogStamp

@dataclass(frozen=True)
class WorldView:
    world: str
    entities: frozenset
    workspace: CatalogStamp
    registry: RegistryStamp
    snapshot: Snapshot

@dataclass(frozen=True)
class WorldReceipt:
    view: WorldView
    custody: BatchReceipt

def capture(workspace, world, entities, expected_workspace, registry, expected_registry):
    if not isinstance(expected_workspace, CatalogStamp) or not isinstance(expected_registry, RegistryStamp):
        raise ValueError('explicit current state commitments required')
    if type(entities) is not frozenset:
        raise ValueError('explicit entity scope required')
    if registry.stamp() != expected_registry:
        raise Conflict('registry state changed')
    _, catalog = workspace._load_expected(expected_workspace)
    rows = workspace._view(catalog, world, entities)
    snap = Snapshot(tuple((world+'/'+p, row['revision'], row['sha256']) for p,row in rows.items()))
    encode(snap)
    if workspace.stamp() != expected_workspace:
        raise ValueError('workspace state changed')
    if registry.stamp() != expected_registry:
        raise Conflict('registry state changed')
    return WorldView(world, entities, expected_workspace, expected_registry, snap)

def read_batch(workspace, registry, view, paths, policy):
    # Separate stores: optimistic validation, not a cross-store transaction.
    if not isinstance(view, WorldView):
        raise ValueError('explicit world view required')
    observed = capture(workspace, view.world, view.entities, view.workspace, registry, view.registry)
    if observed != view:
        raise ValueError('view mismatch')
    data, receipt = registry.resolve_batch(view.snapshot, paths, policy, view.registry)
    if workspace.stamp() != view.workspace:
        raise ValueError('workspace state changed')
    return data, WorldReceipt(view, receipt)
