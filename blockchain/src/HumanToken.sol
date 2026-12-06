// SPDX-License-Identifier: MIT
pragma solidity 0.8.28;
// Experimental source, NOT compiled, audited or deployed. OpenZeppelin Contracts 5.2.0.
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";

contract HumanVesting {
    using SafeERC20 for IERC20;
    IERC20 public immutable token;
    address public immutable beneficiary;
    uint256 public immutable allocation;
    uint256 public immutable initial;
    uint256 public immutable start;
    uint256 public immutable cliffMonth;
    uint256 public immutable endMonth;
    uint256 public released;
    constructor(address recipient,uint256 amount,uint256 initialBps,uint256 cliff,uint256 end) {
        require(recipient != address(0) && end > cliff && initialBps <= 10000,"invalid plan");
        token=IERC20(msg.sender); beneficiary=recipient; allocation=amount;
        initial=amount*initialBps/10000; start=block.timestamp; cliffMonth=cliff; endMonth=end;
    }
    function vested() public view returns(uint256) {
        uint256 m=(block.timestamp-start)/30 days;
        if(m>=endMonth) return allocation;
        if(m<=cliffMonth) return initial;
        return initial+(allocation-initial)*(m-cliffMonth)/(endMonth-cliffMonth);
    }
    function release() external {
        uint256 amount=vested()-released;
        require(amount>0,"nothing vested");
        released+=amount;
        token.safeTransfer(beneficiary,amount);
    }
}
contract HumanToken is ERC20 {
    uint256 public constant MAX_SUPPLY=100_000_000 ether;
    address[5] public vestingWallets;
    // Distinct intended multisig beneficiaries. Addresses alone do not prove independent ownership.
    constructor(address[5] memory recipients) ERC20("HumanBridge Experimental", "HUMTEST") {
        require(block.chainid == 84532 || block.chainid == 31337, "test networks only");
        uint256[5] memory allocations=[uint256(35_000_000 ether),25_000_000 ether,20_000_000 ether,10_000_000 ether,10_000_000 ether];
        uint256[5] memory initialBps=[uint256(0),0,0,0,2000];
        uint256[5] memory cliffs=[uint256(0),3,12,12,0];
        uint256[5] memory ends=[uint256(60),60,60,48,36];
        for(uint256 i=0;i<5;i++) {
            for(uint256 j=0;j<i;j++) require(recipients[i]!=recipients[j],"duplicate beneficiary");
            HumanVesting wallet=new HumanVesting(recipients[i],allocations[i],initialBps[i],cliffs[i],ends[i]);
            vestingWallets[i]=address(wallet);
            _mint(address(wallet),allocations[i]);
        }
        assert(totalSupply()==MAX_SUPPLY);
    }
    // No external mint, admin, upgrade, transfer tax, forced conversion or price support.
}
