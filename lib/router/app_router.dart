import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../data/genre_preference.dart';
import '../data/mock_movies.dart';
import '../data/services/tmdb_movie_service.dart';
import '../models/movie.dart';
import '../screens/home_screen.dart';
import '../screens/main_screen.dart';
import '../screens/movie_detail_screen.dart';
import '../screens/movie_list_screen.dart';
import '../screens/my_page_screen.dart';
import '../screens/my_ratings_screen.dart';
import '../data/services/rating_api_service.dart';
import '../view_models/my_ratings_view_model.dart';
import '../view_models/learning_member_session.dart';
import '../screens/movie_detail_loader.dart';
import '../data/models/tmdb_movie_dto.dart';
import '../screens/member_ratings_screen.dart';
import '../screens/rating_input_screen.dart';
import '../screens/sign_up_screen.dart';
import '../screens/start_screen.dart';
import '../screens/tmdb_home_screen.dart';
import '../screens/tmdb_movie_list_screen.dart';
import '../services/fake_movie_service.dart';
import '../view_models/movie_home_view_model.dart';
import '../view_models/paged_movies_view_model.dart';
import '../view_models/favorites_view_model.dart';
import '../data/services/favorite_api_service.dart';
import '../core/session/session_guard.dart';
import '../screens/movie_search_screen.dart';
import '../screens/favorites_screen.dart';
import '../view_models/auth_view_model.dart';
import '../screens/login_screen.dart';
import '../screens/auth_my_page_screen.dart';
import '../screens/edit_profile_screen.dart';
import '../data/services/auth_api_service.dart';
import '../data/services/app_info_service.dart';
import '../view_models/about_view_model.dart';
import '../screens/about_screen.dart';

String? authRedirect(AuthStatus status, String location) {
  final public = location == '/login' || location == '/register';
  return switch (status) {
    AuthStatus.initializing ||
    AuthStatus.retryRequired => location == '/start' ? null : '/start',
    AuthStatus.signedOut ||
    AuthStatus.authenticating => public ? null : '/login',
    AuthStatus.signedIn => public || location == '/start' ? '/home' : null,
  };
}

abstract final class AppRouter {
  static final router = create(useTmdb: true);

  static GoRouter create({
    String initialLocation = '/start',
    GenrePreferenceStore? genrePreference,
    FakeMovieService movieService = const FakeMovieService(),
    Duration movieRequestTimeout = const Duration(seconds: 4),
    bool useTmdb = false,
    AuthViewModel? auth,
  }) {
    final rootNavigatorKey = GlobalKey<NavigatorState>();

    return GoRouter(
      navigatorKey: rootNavigatorKey,
      initialLocation: initialLocation,
      refreshListenable: auth,
      redirect: auth == null
          ? null
          : (_, state) => authRedirect(auth.status, state.uri.path),
      routes: [
        if (auth != null)
          GoRoute(path: '/login', builder: (_, _) => const LoginScreen()),
        GoRoute(
          path: '/start',
          builder: (context, state) => StartScreen(sessionCheck: auth != null),
        ),
        GoRoute(
          path: '/register',
          builder: (context, state) => const SignUpScreen(),
        ),
        GoRoute(
          path: '/rating-practice',
          builder: (context, state) => const RatingInputScreen(),
        ),
        GoRoute(
          path: '/member-ratings',
          builder: (context, state) => const MemberRatingsScreen(),
        ),
        StatefulShellRoute.indexedStack(
          builder: (context, state, navigationShell) {
            return MainScreen(
              key: ValueKey('main-${auth?.sessionVersion}'),
              navigationShell: navigationShell,
              auth: auth,
            );
          },
          branches: [
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: '/home',
                  builder: (context, state) => useTmdb
                      ? ChangeNotifierProvider(
                          create: (context) => MovieHomeViewModel(
                            context.read<MovieCatalogService>(),
                          )..loadPopular(),
                          child: const TmdbHomeScreen(),
                        )
                      : const HomeScreen(),
                ),
              ],
            ),
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: '/movies',
                  builder: (context, state) {
                    if (useTmdb) {
                      return ChangeNotifierProvider(
                        create: (context) =>
                            PagedMoviesViewModel(
                                context.read<MovieCatalogService>(),
                              )
                              ..loadGenres()
                              ..loadInitial(),
                        child: const TmdbMovieListScreen(),
                      );
                    }
                    final genres = state.uri.queryParameters['genres'];
                    final selectedGenres = genres == null || genres.isEmpty
                        ? <String>{}
                        : genres.split(',').toSet();
                    final stateName = state.uri.queryParameters['state'];
                    final loadMode = MovieLoadMode.values.firstWhere(
                      (mode) => mode.name == stateName,
                      orElse: () => MovieLoadMode.success,
                    );
                    return MovieListScreen(
                      selectedGenres: selectedGenres,
                      initialMode: loadMode,
                      movieService: movieService,
                      requestTimeout: movieRequestTimeout,
                      genrePreference: genrePreference,
                    );
                  },
                ),
              ],
            ),
            StatefulShellBranch(
              routes: [
                GoRoute(
                  path: '/my',
                  builder: (context, state) => auth == null
                      ? const MyPageScreen()
                      : const AuthMyPageScreen(),
                  routes: [
                    GoRoute(
                      path: 'about',
                      parentNavigatorKey: rootNavigatorKey,
                      builder: (_, _) => ChangeNotifierProvider(
                        create: (_) => AboutViewModel(AppInfoService())..load(),
                        child: const AboutScreen(),
                      ),
                    ),
                    if (auth != null)
                      GoRoute(
                        path: 'favorites',
                        parentNavigatorKey: rootNavigatorKey,
                        builder: (context, state) {
                          final guard = context.watch<SessionGuard>();
                          if (!guard.isSignedIn) {
                            return Scaffold(
                              appBar: AppBar(
                                title: const Text('내 즐겨찾기'),
                                centerTitle: true,
                              ),
                              body:
                                  auth.memberStatus ==
                                          MemberLoadStatus.loading ||
                                      auth.memberStatus == MemberLoadStatus.idle
                                  ? const Center(
                                      child: CircularProgressIndicator(),
                                    )
                                  : Center(
                                      child: TextButton(
                                        onPressed: () =>
                                            auth.loadMember(force: true),
                                        child: const Text(
                                          '회원 정보를 확인하지 못했습니다. 다시 시도',
                                        ),
                                      ),
                                    ),
                            );
                          }
                          return ChangeNotifierProvider(
                            key: ValueKey('favorites-${guard.generation}'),
                            create: (context) => FavoritesViewModel(
                              context.read<FavoriteApiService>(),
                              context.read<MovieDetailService>(),
                              guard,
                            )..refresh(),
                            child: const FavoritesScreen(),
                          );
                        },
                      ),
                    if (auth != null)
                      GoRoute(
                        path: 'profile/edit',
                        parentNavigatorKey: rootNavigatorKey,
                        builder: (_, _) => const EditProfileScreen(),
                      ),
                    GoRoute(
                      path: 'ratings',
                      parentNavigatorKey: rootNavigatorKey,
                      builder: (context, state) {
                        if (auth != null) {
                          return ChangeNotifierProvider(
                            key: ValueKey('ratings-${auth.sessionVersion}'),
                            create: (context) =>
                                MyRatingsViewModel.authenticated(
                                  context.read<RatingApiService>(),
                                  context.read<MovieDetailService>(),
                                  auth,
                                  context.read<AuthenticatedRatingApiService>(),
                                )..load(),
                            child: const MyRatingsScreen(),
                          );
                        }
                        final id = context
                            .watch<LearningMemberSession>()
                            .memberId;
                        if (id == null) {
                          return Scaffold(
                            appBar: AppBar(
                              title: const Text('내가 등록한 평점'),
                              centerTitle: true,
                            ),
                            body: Center(
                              child: TextButton(
                                onPressed: () => context.push('/register'),
                                child: const Text('학습용 회원가입이 필요합니다.'),
                              ),
                            ),
                          );
                        }
                        return ChangeNotifierProvider(
                          create: (context) => MyRatingsViewModel(
                            context.read<RatingApiService>(),
                            context.read<MovieDetailService>(),
                            id,
                          )..load(),
                          child: const MyRatingsScreen(),
                        );
                      },
                    ),
                  ],
                ),
              ],
            ),
          ],
        ),
        GoRoute(
          path: '/movies/search',
          parentNavigatorKey: rootNavigatorKey,
          builder: (context, state) => ChangeNotifierProvider(
            create: (context) => PagedMoviesViewModel(
              context.read<MovieCatalogService>(),
              searchService: context.read<MovieSearchService>(),
              searchMode: true,
            ),
            child: const MovieSearchScreen(),
          ),
        ),
        GoRoute(
          parentNavigatorKey: rootNavigatorKey,
          path: '/movies/:movieId',
          builder: (context, state) {
            final movieId = int.tryParse(state.pathParameters['movieId'] ?? '');
            final passedMovie = state.extra;
            if (useTmdb) {
              if (movieId == null || movieId < 1) {
                return const Scaffold(
                  body: Center(child: Text('영화 ID가 올바르지 않습니다.')),
                );
              }
              return MovieDetailLoader(
                movieId: movieId,
                initialMovie:
                    passedMovie is TmdbMovieDto && passedMovie.id == movieId
                    ? passedMovie
                    : null,
              );
            }
            return MovieDetailScreen(
              movie: passedMovie is Movie && passedMovie.id == movieId
                  ? passedMovie
                  : useTmdb
                  ? null
                  : findMovieById(movieId),
            );
          },
        ),
      ],
      errorBuilder: (context, state) => Scaffold(
        appBar: AppBar(title: const Text('페이지를 찾을 수 없어요')),
        body: Center(child: Text(state.error?.toString() ?? '잘못된 경로입니다.')),
      ),
    );
  }
}
