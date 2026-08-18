from setuptools import setup, find_packages

with open("requirements.txt") as f:
    install_requires = f.read().strip().split("\n")

setup(
    name="ominiflow_connector",
    version="0.0.1",
    description="Official OminiFlow ERPNext Connector for WhatsApp Notifications & Messaging",
    author="CodecrispTech",
    author_email="support@ominiflow.com",
    packages=find_packages(),
    zip_safe=False,
    include_package_data=True,
    install_requires=install_requires,
)
