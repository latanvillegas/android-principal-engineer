package __APP_ID__

import org.junit.Assert.assertEquals
import org.junit.Test

class CounterTest {
    @Test fun increments() { assertEquals(2, Counter.increment(1)) }
    @Test fun saturates() { assertEquals(Int.MAX_VALUE, Counter.increment(Int.MAX_VALUE)) }
    @Test fun repairsNegative() { assertEquals(1, Counter.increment(-1)) }
    @Test fun resets() { assertEquals(0, Counter.reset()) }
}
