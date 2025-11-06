import json
from django.contrib.auth import authenticate, login, logout
from django.db import IntegrityError
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator

from .models import User, Post, Comment


def index(request):
    return render(request, "network/index.html")

def user_page(request, username):
    return render(request, "network/user.html", {
        "username": username,
    })

def login_view(request):
    if request.method == "POST":

        # Attempt to sign user in
        username = request.POST["username"]
        password = request.POST["password"]
        user = authenticate(request, username=username, password=password)

        # Check if authentication successful
        if user is not None:
            login(request, user)
            return HttpResponseRedirect(reverse("index"))
        else:
            return render(request, "network/login.html", {
                "message": "Invalid username and/or password."
            })
    else:
        return render(request, "network/login.html")


def logout_view(request):
    logout(request)
    return HttpResponseRedirect(reverse("index"))


def register(request):
    if request.method == "POST":
        username = request.POST["username"]
        email = request.POST["email"]

        # Ensure password matches confirmation
        password = request.POST["password"]
        confirmation = request.POST["confirmation"]
        if password != confirmation:
            return render(request, "network/register.html", {
                "message": "Passwords must match."
            })

        # Attempt to create new user
        try:
            user = User.objects.create_user(username, email, password)
            user.save()
        except IntegrityError:
            return render(request, "network/register.html", {
                "message": "Username already taken."
            })
        login(request, user)
        return HttpResponseRedirect(reverse("index"))
    else:
        return render(request, "network/register.html")

@login_required
@csrf_exempt
def create_post(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST request required."}, status=400)
    
    if request.user.is_authenticated == False:
        return JsonResponse({"error": "User isn't authenticated."}, status=400)
    
    data = json.loads(request.body)
    post = Post(
        user = request.user,
        body = data["body"]
    )
    post.save()

    return JsonResponse({
        "id": post.id,
        "user": post.user.username,
        "body": post.body, 
        "timestamp": post.timestamp, 
        "likes": post.likes.count()
    })


def get_posts(request, page): # to work for getting 'following' or 'all'
    if request.method != "GET":
        return JsonResponse({"error": "GET request required."}, status=400)

    page = page.capitalize()

    if page == "All": 
        posts = Post.objects.all()
    elif page == "Following":
        posts = Post.objects.filter(user__in = request.user.following.all())
    elif page == "Likes":
        posts = request.user.liked_posts.all()
    else:
        return JsonResponse({"error": "Page not found"}, status=404)
    
    posts = posts.order_by("-timestamp").all()

    # pagination
    paginator = Paginator(posts, 10)

    page_number = request.GET.get("page", 1)

    page_obj = paginator.get_page(page_number)

    return JsonResponse({
        "posts": [post.serialize() for post in page_obj],
        "page": page_obj.number,
        "total_pages": paginator.num_pages,
        "has_next": page_obj.has_next(),
        "has_previous": page_obj.has_previous()
    })


def get_user_info(request, username):
    if request.method != "GET":
        return JsonResponse({"error": "GET request required."}, status=400)
    
    user = get_object_or_404(User, username=username)

    # all the user's posts
    posts = Post.objects.filter(user=user).order_by("-timestamp")

    # pagination
    paginator = Paginator(posts, 10)

    page_number = request.GET.get("page", 1)

    page_obj = paginator.get_page(page_number)


    return JsonResponse({
        "username": user.username,
        "followers": user.followers.count(),
        "following": user.following.count(),
        "posts": [post.serialize() for post in page_obj],
        "page": page_obj.number,
        "total_pages": paginator.num_pages,
        "has_next": page_obj.has_next(),
        "has_previous": page_obj.has_previous()
    })

@login_required
@csrf_exempt
def follow_unfollow(request, username):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "You must be logged in to follow."}, status=401)
    
    if request.method != "POST" and request.method != "GET":
        return JsonResponse({"error": "POST or GET request required."}, status=400)
    
    follow = get_object_or_404(User, username=username)
    user = request.user

    if request.method == "POST":
        if user.username == username:
            return JsonResponse({"error": "Following yourself is illegal"}, status=400)

        if follow in user.following.all():
            user.following.remove(follow) # remove user following
            return JsonResponse({"action": "unfollowed"})
        else:
            user.following.add(follow) # add user following
            return JsonResponse({"action": "followed"})
    elif request.method == "GET" and user.username != username:
        if follow in user.following.all():
            return JsonResponse({"status": "following"})
        else:
            return JsonResponse({"status": "not following"})
    
    else:
        return JsonResponse({"response": "user is you"})


@login_required
def following(request):
    return render(request, "network/following.html")


@login_required
@csrf_exempt
def edit_post(request, post_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "You must be logged in to edit posts."}, status=401)
    
    if request.method != "PUT":
        return JsonResponse({"error": "PUT request required."}, status=400)
    
    post = get_object_or_404(Post, id=post_id)

    if post.user != request.user:
        return JsonResponse({"error": "You can only edit your own posts"}, status=400)
    
    data = json.loads(request.body)
    new_body = data.get("body")

    if not new_body:
        return JsonResponse({"error": "No content given"}, status=400)
    
    post.body = new_body
    post.save()

    return JsonResponse({
        "success": "Update successful",
        "body": post.body
    })

@login_required
@csrf_exempt
def like_unlike(request, post_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "You must be logged in to like posts."}, status=401)
    
    post = get_object_or_404(Post, id=post_id)
    user = request.user

    if post.user == user:
        return JsonResponse({"error": "You can't like your own posts"}, status=400)

    if request.method == "PUT":
        if post in user.liked_posts.all():
            post.likes.remove(user)
            return JsonResponse({"action": "unliked"})
        else:
            post.likes.add(user)
            return JsonResponse({"action": "liked"})
    elif request.method == "GET":
        if post in user.liked_posts.all():
            return JsonResponse({"inliked": "yes"})
        else:
            return JsonResponse({"inliked": "no"})
    else:
        return JsonResponse({"error": "PUT or GET request required."}, status=400)

@login_required
def likes(request):
    return render(request, "network/likes.html")

def get_post_comments(request, post_id):

    if request.method == "GET":
        post = get_object_or_404(Post, id=post_id)

        # get comments based on the post
        comments = post.post_comments.all()
        comments = comments.order_by("-timestamp").all()

        return JsonResponse({
            "comments": [comment.serialize() for comment in comments]
        })
    else:
        return JsonResponse({"error": "GET request required."}, status=400)
    
@login_required
@csrf_exempt
def comment_post(request, post_id):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "You must be logged in to comment on posts."}, status=401)
    
    if request.method == "POST":
        post = get_object_or_404(Post, id=post_id)
        
        data = json.loads(request.body)
        comment = Comment(
            user = request.user,
            post = post,
            body = data["body"]
        )
        comment.save()

        return JsonResponse({
            "id": comment.id,
            "user": comment.user.username,
            "post_id": comment.post.id,
            "body": comment.body,
            "timestamp": comment.timestamp
        })
    else:
        return JsonResponse({"error": "POST request required."}, status=400)
    
def not_found(request):
    return render(request, "network/page-not-found.html")