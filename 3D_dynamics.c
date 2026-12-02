#include "3D_head.h"

int main(int argc, char *argv[]) {

    if (argc < 8) {
        fprintf(stderr,
            "Usage:\n"
            "%s adjacency_file max_exc_weight max_inh_weight noise_max sim_time seed sim_number\n",
            argv[0]
        );
        return 1;
    }

    const char *adj_filename = argv[1];
    double max_exc_weight = atof(argv[2]);
    double max_inh_weight = atof(argv[3]);
    double noise_max = atof(argv[4]);
    int SIM_TIME = atoi(argv[5]);
    unsigned int seed = (unsigned int)atoi(argv[6]);
    int sim_number = atoi(argv[7]);

    // Antes se hacía ini_ran(time(NULL)) y la semilla no se usaba: dos dinámicas lanzadas en el mismo segundo eran idénticas.
    // seed = 0 --> semilla aleatoria (reloj + proceso). Se suma sim_number para que cada simulación sea una realización distinta y reproducible
    if (seed == 0){
        seed = (unsigned int)seed_from_clock();
    }
    ini_ran((int)(seed + (unsigned int)sim_number));

    int N = get_matrix_size(adj_filename);
    if (N <= 0) {
        fprintf(stderr, "Could not determine matrix size.\n");
        return 1;
    }

    uint8_t *A = (uint8_t *)malloc(N * N * sizeof(uint8_t));
    if (!A) {
        fprintf(stderr, "Memory allocation error for adjacency matrix.\n");
        return 1;
    }

    if (load_adjacency_matrix(adj_filename, A, N) != 0) {
        free(A);
        return 1;
    }

    // printf("Adjacency matrix loaded successfully. Size: %d x %d\n", N, N);

    char output_filename[MAX_STRING_LENGTH];
    if (make_output_filename(adj_filename, max_exc_weight, output_filename, sizeof(output_filename), sim_number) != 0) {
        free(A);
        return 1;
    }

    if (simulate_izhikevich(
            A,
            N,
            SIM_TIME,
            max_exc_weight,
            max_inh_weight,
            noise_max,
            output_filename
        ) != 0) {
        free(A);
        return 1;
    }

    free(A);
    return 0;
}