# Why an EC2 instance cannot reach the internet

For an instance in a public subnet, check all of these:
1. An internet gateway is attached to the VPC.
2. The subnet's route table has a route for 0.0.0.0/0 to that internet gateway.
3. The instance has a public IPv4 address or an Elastic IP.
4. The security group allows the outbound traffic. Security groups are stateful, so replies are allowed automatically.
5. The network ACL allows the traffic in both directions. Network ACLs are stateless, so return traffic on ephemeral ports must be allowed.

For an instance in a private subnet, the 0.0.0.0/0 route should point to a NAT gateway or NAT instance that sits in a public subnet.
