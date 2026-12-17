from sandbox.sandbox_config import SandboxConfig

from .sandbox import Sandbox


def main():
    config: SandboxConfig = SandboxConfig(max_execution_time_seconds=1)
    config.authorized_imports.append("time")

    sandbox: Sandbox = Sandbox(config)

    print(sandbox.execute("print('Hello world')"))
    print(sandbox.execute("x = 5"))
    print(sandbox.execute("print(x + 1)"))  # ('6\n', '')
    print(sandbox.execute("1/0"))  # ZeroDivisionError in stderr
    print(sandbox.execute("undefined_name"))  # NameError in stderr
    print(sandbox.execute("def f(:"))  # SyntaxError in stderr
    print(sandbox.execute("class A:\n    pass\nprint(A())"))
    print(
        sandbox.execute(
            "def fact(n): return 1 if n < 2 else n * fact(n-1)\nprint(fact(5))"
        )
    )
    print(sandbox.execute("from re import compile"))
    print(sandbox.execute("from ..re import compile"))
    print(
        sandbox.execute("""
import time
def my_task():
    for i in range(6):
        print(f"I am working something long running, step {i}")
        time.sleep(1)
""")
    )
    print(sandbox.execute("my_task()"))

    print(
        sandbox.execute("""
import time
def my_mem():
    a = [0] * 10**8
""")
    )
    print(sandbox.execute("my_mem()"))
    # print(sandbox.refresh_ns())
    print(sandbox.execute("sum(range(10**30))"))

    sandbox.stop()


if __name__ == "__main__":
    main()
