from setuptools import setup, find_packages

setup(
    name="devmind",
    version="0.1.0",
    description="A free AI coding assistant for the terminal",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "httpx>=0.27",
        "rich>=13.0",
        "prompt_toolkit>=3.0",
    ],
    entry_points={
    "console_scripts": [
        "dmind=devmind.__main__:main",
    ],
},
)