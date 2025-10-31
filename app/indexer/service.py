import asyncio
from typing import Optional, Dict
from contextlib import asynccontextmanager

from fastapi import FastAPI, BackgroundTasks, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from configuration import get_conf
from db.session_manager import DatabaseSessionManager
from indexer.chains.ton.client import TONChainClient
from indexer.core.indexer_engine import IndexerEngine
from indexer.metrics.router import get_metrics_router


conf = get_conf()
indexer_engines: Dict[str, IndexerEngine] = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for indexer service"""
    yield
    
    for engine in indexer_engines.values():
        await engine.stop()


app = FastAPI(
    title="Blockchain Indexer Service",
    version="0.1.0",
    lifespan=lifespan
)

app.include_router(get_metrics_router())


@app.post("/indexer/start")
async def start_indexer(
    chain: str = "ton",
    start_block: Optional[int] = None,
    end_block: Optional[int] = None,
    background_tasks: BackgroundTasks = Depends()
):
    """Start indexing for a chain"""
    
    if chain in indexer_engines:
        return {"status": "already_running", "chain": chain}
    
    if chain == 'ton':
        client = TONChainClient(
            network=conf.indexer.ton_network,
            liteserver_index=conf.indexer.ton_liteserver_index,
            trust_level=conf.indexer.ton_trust_level,
            timeout=conf.indexer.ton_timeout
        )
    else:
        return {"status": "error", "message": f"Chain {chain} not yet implemented"}
    
    db_manager = DatabaseSessionManager()
    session = db_manager.session_maker()
    
    engine = IndexerEngine(
        session=session,
        chain_client=client,
        chain=chain,
        finality_lag=conf.indexer.finality_lag,
        batch_size=conf.indexer.batch_size,
        max_parallel_blocks=conf.indexer.max_parallel_blocks
    )
    
    indexer_engines[chain] = engine
    
    async def run_indexer():
        try:
            await engine.index_from_block(
                start_block=start_block,
                end_block=end_block,
                dry_run=False
            )
        except Exception as e:
            print(f"Error in indexer: {e}")
        finally:
            if chain in indexer_engines:
                del indexer_engines[chain]
    
    if background_tasks:
        background_tasks.add_task(run_indexer)
    
    return {"status": "started", "chain": chain}


@app.post("/indexer/stop")
async def stop_indexer(chain: str = "ton"):
    """Stop indexing for a chain"""
    
    if chain not in indexer_engines:
        return {"status": "not_running", "chain": chain}
    
    engine = indexer_engines[chain]
    await engine.stop()
    del indexer_engines[chain]
    
    return {"status": "stopped", "chain": chain}


@app.get("/indexer/status")
async def get_status():
    """Get status of all indexers"""
    
    statuses = {}
    for chain, engine in indexer_engines.items():
        statuses[chain] = {
            "running": True,
            "metrics": engine.get_metrics()
        }
    
    return {"indexers": statuses}
