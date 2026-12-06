// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;
import {Test} from "forge-std/Test.sol";
import {HumanToken, HumanVesting} from "../src/HumanToken.sol";
contract HumanTokenTest is Test {
    HumanToken token;
    address[5] recipients;
    function setUp() public {
        vm.chainId(31337);
        for(uint i=0;i<5;i++) recipients[i]=address(uint160(100+i));
        token=new HumanToken(recipients);
    }
    function testSupply() public view { assertEq(token.totalSupply(),100_000_000 ether); }
    function testInitialLiquidity() public {
        HumanVesting v=HumanVesting(token.vestingWallets(4));
        v.release(); assertEq(token.balanceOf(recipients[4]),2_000_000 ether);
        vm.expectRevert(); v.release();
    }
    function testFounderLock() public {
        HumanVesting v=HumanVesting(token.vestingWallets(3));
        vm.warp(block.timestamp+360 days); assertEq(v.vested(),0);
        vm.warp(block.timestamp+1440 days); v.release();
        assertEq(token.balanceOf(recipients[3]),10_000_000 ether);
    }
    function testRejectMainnet() public { vm.chainId(1); vm.expectRevert(); new HumanToken(recipients); }
    function testRejectBaseMainnet() public { vm.chainId(8453); vm.expectRevert(); new HumanToken(recipients); }
    function testDuplicateRecipients() public { recipients[1]=recipients[0]; vm.expectRevert(); new HumanToken(recipients); }
    function testZeroRecipient() public { recipients[2]=address(0); vm.expectRevert(); new HumanToken(recipients); }
    function testAllocation() public view {
        uint256[5] memory a=[uint256(35_000_000 ether),25_000_000 ether,20_000_000 ether,10_000_000 ether,10_000_000 ether];
        uint256 sum;
        for(uint i=0;i<5;i++){
            HumanVesting v=HumanVesting(token.vestingWallets(i));
            assertEq(v.beneficiary(),recipients[i]);
            assertEq(v.allocation(),a[i]);
            assertEq(token.balanceOf(address(v)),a[i]);
            sum+=a[i];
        }
        assertEq(sum,token.totalSupply());
    }
    function testReleaseCannotRedirect() public {
        HumanVesting v=HumanVesting(token.vestingWallets(4));
        address stranger=address(999);
        vm.prank(stranger); v.release();
        assertEq(token.balanceOf(stranger),0);
        assertEq(token.balanceOf(recipients[4]),2_000_000 ether);
    }
    function testFuzzVestingMonotone(uint8 index,uint16 first,uint16 second) public {
        HumanVesting v=HumanVesting(token.vestingWallets(bound(index,0,4)));
        uint256 t1=bound(first,0,3650);
        uint256 t2=bound(second,t1,3650);
        vm.warp(v.start()+t1*1 days); uint256 a=v.vested();
        vm.warp(v.start()+t2*1 days); uint256 b=v.vested();
        assertGe(b,a); assertLe(b,v.allocation());
        if(b>0){v.release(); assertEq(v.released(),b); assertEq(token.balanceOf(v.beneficiary()),b);}
        assertEq(token.totalSupply(),token.MAX_SUPPLY());
    }
    function testTransferAfterRelease() public {
        HumanVesting v=HumanVesting(token.vestingWallets(4));
        v.release();
        vm.prank(recipients[4]); token.transfer(address(999),100 ether);
        assertEq(token.balanceOf(address(999)),100 ether);
        assertEq(token.totalSupply(),token.MAX_SUPPLY());
    }
}
