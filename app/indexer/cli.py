import asyncio
import click
from sqlalchemy.ext.asyncio import AsyncSession

from configuration import get_conf
from db.session_manager import DatabaseSessionManager
from indexer.chains.ton.client import TONChainClient
from indexer.core.indexer_engine import IndexerEngine


@click.command()
@click.option('--chain', type=click.Choice(['ton', 'eth', 'sol']), default='ton', help='Blockchain network')
@click.option('--start-block', type=int, help='Starting block number')
@click.option('--end-block', type=int, help='Ending block number (optional)')
@click.option('--parallelism', type=int, default=10, help='Number of parallel blocks to process')
@click.option('--dry-run', is_flag=True, help='Test mode without writing to database')
@click.option('--daemon', is_flag=True, help='Run as daemon (future implementation)')
def main(chain, start_block, end_block, parallelism, dry_run, daemon):
    """Blockchain event indexer CLI"""
    
    conf = get_conf()
    
    if chain == 'ton':
        client = TONChainClient(
            network=conf.indexer.ton_network,
            liteserver_index=conf.indexer.ton_liteserver_index,
            trust_level=conf.indexer.ton_trust_level,
            timeout=conf.indexer.ton_timeout
        )
    else:
        click.echo(f"Chain {chain} not yet implemented", err=True)
        return
    
    async def run_indexer():
        db_manager = DatabaseSessionManager()
        async with db_manager.session_maker() as session:
            engine = IndexerEngine(
                session=session,
                chain_client=client,
                chain=chain,
                finality_lag=conf.indexer.finality_lag,
                batch_size=conf.indexer.batch_size,
                max_parallel_blocks=parallelism
            )
            
            try:
                await engine.index_from_block(
                    start_block=start_block,
                    end_block=end_block,
                    dry_run=dry_run
                )
                
                metrics = engine.get_metrics()
                click.echo(f"Indexing completed. Metrics: {metrics}")
            except KeyboardInterrupt:
                click.echo("Indexing interrupted by user")
            except Exception as e:
                click.echo(f"Error during indexing: {e}", err=True)
                raise
    
    asyncio.run(run_indexer())


if __name__ == '__main__':
    main()
