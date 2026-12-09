from .sandbox import Sandbox


def main():
    sandbox: Sandbox = Sandbox()

    # print(sandbox.execute("print('Hello world')"))
    # print(sandbox.execute("x = 5"))
    # print(sandbox.execute("print(x + 1)"))  # ('6\n', '')
    # print(sandbox.execute("1/0"))  # ZeroDivisionError in stderr
    # print(sandbox.execute("undefined_name"))  # NameError in stderr
    # print(sandbox.execute("def f(:"))  # SyntaxError in stderr
    # print(sandbox.execute("class A:\n    pass\nprint(A())"))
    # print(
    #     sandbox.execute(
    #         "def fact(n): return 1 if n < 2 else n * fact(n-1)\nprint(fact(5))"
    #     )
    # )
    # print(sandbox.execute("from re import compile")[0])
    # print(sandbox.execute("from ..re import compile")[0])

    sandbox.interactive()


if __name__ == "__main__":
    main()
