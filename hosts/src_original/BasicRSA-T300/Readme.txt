1.Home directory includes:
 
1.1 src
 
	--- VHDL codes implementing RSA Public Key Cypher, along with a testbench. 

1.2 BasicRSA-T300.pdf 


2.Trojan
  
Trojan Description
	Trojan leaks inExp (private key exponent (e)) after a certain number of encryption. Trojan trigger is a counter.


Trojan Taxonomy
	Insertion phase: Design
	Abstraction level: Register-transfer level 
	Activation mechanism: Internally Time Based
	Effects: Leak information
	Location: Processor
	Physical characteristics: Functional

3. Implementation
	The RSA Public Key Cypher was evaluated in Xilinx ISE Design Suite 13.3.
