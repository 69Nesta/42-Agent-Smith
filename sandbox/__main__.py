from sandbox.sandbox import Sandbox


def main():
    sandbox: Sandbox = Sandbox()
    print(sandbox.execute("print('Hello world')"))

if __name__ == "__main__":
    main()
