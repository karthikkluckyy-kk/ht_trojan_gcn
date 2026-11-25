1.Home directory includes:
 
1.1 src
 
	--- VHDL codes implementing RSA Public Key Cypher, along with a testbench. 

1.2 BasicRSA-T200.pdf 


2.Trojan
  
Trojan Description
	The Trojan disables encoding by setting inExp to 1, at the transmitter end. The same Trojan at the receiver end causes the denial of service by disabling decoding.


Trojan Taxonomy
	Insertion phase: Design
	Abstraction level: Register-transfer level 
	Activation mechanism: Externally User Input
	Effects: Denial of service
	Location: Processor
	Physical characteristics: Functional

3. Implementation
	The RSA Public Key Cypher was evaluated in Xilinx ISE Design Suite 13.3.
