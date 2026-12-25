"""Runs many conversations at the same time and stops safely. Used by both tests. Taken over from chatbot-sycophancy."""

from concurrent.futures import ThreadPoolExecutor, as_completed

from .llm import BudgetExceeded


def run_jobs(jobs: dict, on_rows, workers: int = 4) -> list[str]:
    """jobs: {name: function that returns rows}. Calls on_rows(rows) after each one.

    Returns the problems. Stops at the cost limit, after five errors in a row (no
    credit, wrong key, no internet), or with Ctrl-C. Finished results are kept.
    """
    problems: list[str] = []
    done = in_a_row = 0
    pool = ThreadPoolExecutor(max_workers=workers)
    futures = {pool.submit(job): name for name, job in jobs.items()}
    try:
        for future in as_completed(futures):
            name = futures[future]
            done += 1
            try:
                rows = future.result()
            except BudgetExceeded:
                raise
            except Exception as error:
                problems.append(f"{name}: {type(error).__name__}: {error}")
                print(f"[{done}/{len(jobs)}] {name}: ERROR {type(error).__name__}: {error}", flush=True)
                in_a_row += 1
                if in_a_row == 5:
                    print("\nFive conversations in a row failed, so the run stops here.")
                    break
                continue
            in_a_row = 0
            print(f"[{done}/{len(jobs)}] {name}: {on_rows(rows)}", flush=True)
    except BudgetExceeded as stop:
        print(f"\n{stop}")
        problems.append(str(stop))
    except KeyboardInterrupt:
        print("\nStopped by you.")
        problems.append("Stopped by the user.")
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
    return problems
