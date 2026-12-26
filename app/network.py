"""Builds broken or healthy VPCs in moto, then inspects them with read-only boto3 calls."""
from threading import Lock

import boto3
from moto import mock_aws

SCENARIOS = ("healthy", "no_gateway", "no_route", "blocked_egress", "no_public_ip")
_lock = Lock()  # moto patches boto3 globally


def build(ec2, scenario: str) -> str:
    vpc = ec2.create_vpc(CidrBlock="10.0.0.0/16")["Vpc"]["VpcId"]
    subnet = ec2.create_subnet(VpcId=vpc, CidrBlock="10.0.1.0/24")["Subnet"]["SubnetId"]
    table = ec2.create_route_table(VpcId=vpc)["RouteTable"]["RouteTableId"]
    ec2.associate_route_table(RouteTableId=table, SubnetId=subnet)
    if scenario != "no_gateway":
        gateway = ec2.create_internet_gateway()["InternetGateway"]["InternetGatewayId"]
        ec2.attach_internet_gateway(InternetGatewayId=gateway, VpcId=vpc)
        if scenario != "no_route":
            ec2.create_route(RouteTableId=table, DestinationCidrBlock="0.0.0.0/0",
                             GatewayId=gateway)
    group = ec2.create_security_group(GroupName="web", Description="web", VpcId=vpc)["GroupId"]
    if scenario == "blocked_egress":
        ec2.revoke_security_group_egress(GroupId=group, IpPermissions=[
            {"IpProtocol": "-1", "IpRanges": [{"CidrIp": "0.0.0.0/0"}]}])
    run = ec2.run_instances(ImageId="ami-12345678", MinCount=1, MaxCount=1, NetworkInterfaces=[{
        "DeviceIndex": 0, "SubnetId": subnet, "Groups": [group],
        "AssociatePublicIpAddress": scenario != "no_public_ip"}])
    return run["Instances"][0]["InstanceId"]


def inspect(ec2, instance_id: str) -> list[str]:
    reply = ec2.describe_instances(InstanceIds=[instance_id])
    instance = reply["Reservations"][0]["Instances"][0]
    vpc, subnet = instance["VpcId"], instance["SubnetId"]
    findings = []
    if not ec2.describe_internet_gateways(
            Filters=[{"Name": "attachment.vpc-id", "Values": [vpc]}])["InternetGateways"]:
        findings.append("No internet gateway is attached to the VPC.")
    tables = ec2.describe_route_tables(
        Filters=[{"Name": "association.subnet-id", "Values": [subnet]}])["RouteTables"]
    if not tables:
        tables = ec2.describe_route_tables(Filters=[
            {"Name": "vpc-id", "Values": [vpc]},
            {"Name": "association.main", "Values": ["true"]}])["RouteTables"]
    if not any(r.get("DestinationCidrBlock") == "0.0.0.0/0"
               and r.get("GatewayId", "").startswith("igw-")
               for t in tables for r in t["Routes"]):
        findings.append("The subnet route table has no 0.0.0.0/0 route to an internet gateway.")
    if not instance.get("PublicIpAddress"):
        findings.append("The instance has no public IP address.")
    ids = [g["GroupId"] for nic in instance["NetworkInterfaces"] for g in nic["Groups"]]
    groups = ec2.describe_security_groups(GroupIds=ids)["SecurityGroups"]
    if not any(g["IpPermissionsEgress"] for g in groups):
        findings.append("The security groups allow no outbound traffic.")
    return findings


def diagnose(scenario: str) -> list[str]:
    with _lock, mock_aws():
        ec2 = boto3.client("ec2", region_name="us-east-1",
                           aws_access_key_id="test", aws_secret_access_key="test")
        return inspect(ec2, build(ec2, scenario))
