#include <pybind11/pybind11.h>

int add(int a, int b) {
    return a + b;
}

PYBIND11_MODULE(hexcore, m) {
    m.doc() = "Hex game core or sum";
    m.def("add", &add, "adding entire TWO integers (so wow)");
}