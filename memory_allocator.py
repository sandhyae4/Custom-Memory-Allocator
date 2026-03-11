import utils.transport
import utils.session
class MemoryBlock:
    def __init__(self, start, size, allocated=False):
        self.start = start
        self.size = size
        self.allocated = allocated
        self.process_id = None

class MemoryAllocator:
    def __init__(self, total_size=1024):
        self.total_size = total_size
        self.blocks = [MemoryBlock(0, total_size, False)]
        self.allocations = {}
        self.strategy = 'first-fit'
        
    def malloc(self, process_id, size):
        """Allocate memory block"""
        if size <= 0:
            return None, "Invalid size"
        
        if self.strategy == 'first-fit':
            block = self._first_fit(size)
        elif self.strategy == 'best-fit':
            block = self._best_fit(size)
        else:
            return None, "Unknown strategy"
        
        if not block:
            return None, "Out of memory"
        
        # Split block if needed
        if block.size > size:
            new_block = MemoryBlock(block.start + size, block.size - size, False)
            self.blocks.insert(self.blocks.index(block) + 1, new_block)
            block.size = size
        
        block.allocated = True
        block.process_id = process_id
        self.allocations[process_id] = block
        
        return block.start, f"Allocated {size} bytes at address {block.start}"
    
    def _first_fit(self, size):
        """Find first block that fits"""
        for block in self.blocks:
            if not block.allocated and block.size >= size:
                return block
        return None
    
    def _best_fit(self, size):
        """Find smallest block that fits"""
        best = None
        for block in self.blocks:
            if not block.allocated and block.size >= size:
                if best is None or block.size < best.size:
                    best = block
        return best
    
    def free(self, process_id):
        """Free allocated memory"""
        if process_id not in self.allocations:
            return False, "Process not found"
        
        block = self.allocations[process_id]
        block.allocated = False
        block.process_id = None
        del self.allocations[process_id]
        
        # Merge adjacent free blocks
        self._merge_blocks()
        
        return True, f"Freed memory for process {process_id}"
    
    def _merge_blocks(self):
        """Merge adjacent free blocks to reduce fragmentation"""
        i = 0
        while i < len(self.blocks) - 1:
            current = self.blocks[i]
            next_block = self.blocks[i + 1]
            
            if not current.allocated and not next_block.allocated:
                current.size += next_block.size
                self.blocks.pop(i + 1)
            else:
                i += 1
    
    def defragment(self):
        """Compact memory by moving allocated blocks together"""
        allocated_blocks = [b for b in self.blocks if b.allocated]
        
        if not allocated_blocks:
            self.blocks = [MemoryBlock(0, self.total_size, False)]
            return 0
        
        # Move all allocated blocks to start
        current_pos = 0
        new_blocks = []
        
        for block in allocated_blocks:
            new_block = MemoryBlock(current_pos, block.size, True)
            new_block.process_id = block.process_id
            self.allocations[block.process_id] = new_block
            new_blocks.append(new_block)
            current_pos += block.size
        
        # Add remaining free space
        if current_pos < self.total_size:
            new_blocks.append(MemoryBlock(current_pos, self.total_size - current_pos, False))
        
        old_count = len(self.blocks)
        self.blocks = new_blocks
        
        return old_count - len(new_blocks)
    
    def get_fragmentation(self):
        """Calculate external fragmentation"""
        free_blocks = [b for b in self.blocks if not b.allocated]
        if not free_blocks:
            return 0, 0
        
        total_free = sum(b.size for b in free_blocks)
        largest_free = max(b.size for b in free_blocks)
        
        if total_free == 0:
            return 0, 0
        
        fragmentation = ((total_free - largest_free) / total_free) * 100
        return fragmentation, len(free_blocks)
    
    def get_stats(self):
        """Get memory statistics"""
        allocated = sum(b.size for b in self.blocks if b.allocated)
        free = sum(b.size for b in self.blocks if not b.allocated)
        frag, free_count = self.get_fragmentation()
        
        return {
            'total': self.total_size,
            'allocated': allocated,
            'free': free,
            'utilization': (allocated / self.total_size) * 100,
            'fragmentation': frag,
            'free_blocks': free_count,
            'total_blocks': len(self.blocks)
        }
    
    def visualize(self):
        """Visualize memory layout"""
        scale = 50 / self.total_size
        result = []
        
        for block in self.blocks:
            width = max(1, int(block.size * scale))
            if block.allocated:
                result.append(f"[{block.process_id}]" * width)
            else:
                result.append("." * width)
        
        return ''.join(result)
    
    def set_strategy(self, strategy):
        """Set allocation strategy"""
        if strategy in ['first-fit', 'best-fit']:
            self.strategy = strategy
            return True
        return False

def main():
    print("=== Custom Memory Allocator ===\n")
    
    allocator = MemoryAllocator(1024)
    
    print("Commands:")
    print("  malloc <pid> <size>    - Allocate memory")
    print("  free <pid>             - Free memory")
    print("  defrag                 - Defragment memory")
    print("  strategy <type>        - Set strategy (first-fit/best-fit)")
    print("  stats                  - Show statistics")
    print("  visual                 - Visualize memory")
    print("  list                   - List all blocks")
    print("  help                   - Show examples")
    print("  exit                   - Quit\n")
    
    while True:
        try:
            cmd = input("mem> ").strip()
            
            if not cmd:
                continue
            
            parts = cmd.split()
            command = parts[0]
            
            if command == 'exit':
                break
            
            elif command == 'malloc' and len(parts) >= 3:
                pid = parts[1]
                size = int(parts[2])
                addr, msg = allocator.malloc(pid, size)
                if addr is not None:
                    print(f"✓ {msg}\n")
                else:
                    print(f"✗ Error: {msg}\n")
            
            elif command == 'free' and len(parts) >= 2:
                pid = parts[1]
                success, msg = allocator.free(pid)
                if success:
                    print(f"✓ {msg}\n")
                else:
                    print(f"✗ Error: {msg}\n")
            
            elif command == 'defrag':
                merged = allocator.defragment()
                print(f"✓ Defragmentation complete")
                print(f"  Merged {merged} blocks\n")
            
            elif command == 'strategy' and len(parts) >= 2:
                strategy = parts[1]
                if allocator.set_strategy(strategy):
                    print(f"✓ Strategy set to: {strategy}\n")
                else:
                    print(f"✗ Invalid strategy. Use 'first-fit' or 'best-fit'\n")
            
            elif command == 'stats':
                stats = allocator.get_stats()
                print("Memory Statistics:")
                print(f"  Total Memory: {stats['total']} bytes")
                print(f"  Allocated: {stats['allocated']} bytes ({stats['utilization']:.1f}%)")
                print(f"  Free: {stats['free']} bytes")
                print(f"  Fragmentation: {stats['fragmentation']:.1f}%")
                print(f"  Free Blocks: {stats['free_blocks']}")
                print(f"  Total Blocks: {stats['total_blocks']}")
                print(f"  Strategy: {allocator.strategy}\n")
            
            elif command == 'visual':
                visual = allocator.visualize()
                print("Memory Layout:")
                print(f"  {visual}")
                print(f"  [PID] = allocated, . = free\n")
            
            elif command == 'list':
                print("Memory Blocks:")
                for i, block in enumerate(allocator.blocks):
                    status = f"allocated to {block.process_id}" if block.allocated else "free"
                    print(f"  {i}. Address {block.start}-{block.start + block.size - 1}: {block.size} bytes ({status})")
                print()
            
            elif command == 'help':
                print("Examples:")
                print("  malloc P1 100       - Allocate 100 bytes to process P1")
                print("  malloc P2 200       - Allocate 200 bytes to process P2")
                print("  free P1             - Free memory for P1")
                print("  defrag              - Compact memory")
                print("  strategy best-fit   - Use best-fit strategy")
                print("  strategy first-fit  - Use first-fit strategy")
                print("  stats               - Show memory statistics")
                print("  visual              - Show memory layout")
                print("  list                - List all blocks\n")
            
            else:
                print("Invalid command. Type 'help' for examples.\n")
                
        except KeyboardInterrupt:
            print("\n\nExiting...")
            break
        except Exception as e:
            print(f"Error: {e}\n")

if __name__ == '__main__':
    main()
