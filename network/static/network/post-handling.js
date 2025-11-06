let currentPage = 1;
let currentSection = "all";

// for all pages to load posts specific to them :)
function load_posts(page, pageNum = 1) {
    console.log(`Loading ${page}`);

    currentSection = page;
    currentPage = pageNum;

    fetch(`posts/${page}?page=${pageNum}`)
    .then(response => response.json())
    .then(result => {
        
        if (result.error) {
            redirect_not_found();
        }
        
        console.log(`One returned post: ${result.posts[0]}`);

        const container = document.querySelector('#posts-container');
        container.innerHTML = '';

        if (result.posts.length === 0) {
            const header = document.createElement('h3');
            header.classList.add('none-yet');
            header.textContent = "No posts yet!";
            container.appendChild(header);
        }
        else {
            render_posts(result.posts);
            render_pagination(result);
        } 
    })
    .catch(error => {
        console.log('Error:', error);

        redirect_not_found();
    })
}

function render_posts(posts) {
    const container = document.querySelector('#posts-container');
    container.innerHTML = ''; // clear posts that may exist already

    const template = document.querySelector('#post-template'); // get the template that exists in layout html

    posts.forEach(post => {
        const postClone = template.content.cloneNode(true);

        // set up links to profiles
        const userLink = postClone.querySelector('.post-user-link');
        userLink.textContent = post.user;
        userLink.href = `/users/${post.user}`;

        const postBody = postClone.querySelector('.post-body');
        postBody.textContent = post.body;
        postClone.querySelector('.post-timestamp').textContent = new Date(post.timestamp).toLocaleString();
        
        const likeCount = postClone.querySelector('.like-count')
        likeCount.textContent = post.likes;

        // editing posts
        const editButton = postClone.querySelector('.edit-button');
        if (CURRENT_USER === post.user) {
            editButton.style.display = 'inline-block';
            editButton.onclick = function() {
                enable_post_edit(post, postBody, editButton)
            }
        }

        // like buttons
        const likeButton = postClone.querySelector('.like-button');
        const postLikesDiv = postClone.querySelector('.post-likes');
        
        if (CURRENT_USER != post.user) {
            
            likeButton.onclick = function() {
                handle_likes(post.id, likeCount, postLikesDiv)
            }

            if (CURRENT_USER) {
                // initial rendering check
                check_liked(post.id, postLikesDiv)
            }
        }

        // comments section
        const commentsSection = postClone.querySelector('.post-comments');
        const toggleButton = postClone.querySelector('.toggle-comments');
        const commentsContainer = postClone.querySelector('.comments-container');
        const commentForm = postClone.querySelector('.comment-form');

        toggleButton.onclick = function() {
            if (commentsSection.style.display === 'none') {
                commentsSection.style.display = 'block';
                toggleButton.textContent = 'Hide Comments';

                // if there is a user signed in, show comment form and allow submissions
                if (CURRENT_USER) {
                    commentForm.onsubmit = function(event) {
                        event.preventDefault();

                        const body = commentForm.querySelector('.comment-box');

                        fetch(`/make_comment/${post.id}`, {
                            method: "POST",
                            body: JSON.stringify({
                                body: body.value
                            })
                        })
                        .then(response => response.json())
                        .then(result => {
                            console.log(result);

                            // make a comment for the user to see the result
                            const commentClone = document.querySelector('#comment-template').content.cloneNode(true);
                            
                            const commentUserLink = commentClone.querySelector('.comment-user-link');
                            commentUserLink.textContent = result.user;
                            commentUserLink.href = `/users/${result.user}`;

                            commentClone.querySelector('.comment-body').textContent = result.body;
                            commentClone.querySelector('.comment-timestamp').textContent = new Date(result.timestamp).toLocaleString();

                            commentsContainer.append(commentClone);
                            body.value = ''; // clear textarea
                        })
                        .catch(error => {
                            console.log('Error:', error);
                        })
                    }
                }
                else {
                    commentForm.style.display = 'none';
                }

                // get all comments
                render_comments(post.id, commentsContainer)
            } else {
                commentsSection.style.display = 'none';
                toggleButton.textContent = 'Show Comments';

                // clear container
                commentsContainer.innerHTML = '';
            }
        };

        // add to posts
        container.append(postClone);
    })
}

function render_pagination(result) {
    const container = document.querySelector('#posts-container');

    const paginationDiv = document.createElement('div');
    paginationDiv.id = "pagination-controls";

    if (result.has_previous) {
        const previousPage = document.createElement('button');
        previousPage.id = "previous-page";

        previousPage.textContent = "Previous";
        previousPage.onclick = function() {
            load_posts(currentSection, result.page - 1);
        }
        paginationDiv.appendChild(previousPage);
    }

    const pageInfo = document.createElement('span');
    pageInfo.id = "page-info";
    pageInfo.textContent = `Page ${result.page} of ${result.total_pages}`;
    
    paginationDiv.appendChild(pageInfo);

    if (result.has_next) {
        const nextPage = document.createElement('button');
        nextPage.id = "next-page";

        nextPage.textContent = "Next";
        nextPage.onclick = function() {
            load_posts(currentSection, result.page + 1);
        }
        paginationDiv.appendChild(nextPage);
    }

    container.appendChild(paginationDiv);
}

function enable_post_edit(post, postBody, editButton) {
    const textarea = document.createElement('textarea');
    textarea.value = post.body;
    postBody.replaceWith(textarea);

    editButton.textContent = 'Save';
    editButton.onclick = function() {
        
        // stop spam
        editButton.disabled = true;
        editButton.textContent = 'Saving...';
        
        fetch(`/edit_post/${post.id}`, {
            method: 'PUT',
            body: JSON.stringify({
                body: textarea.value
            })
        })
        .then(response => response.json())
        .then(result => {
            console.log(result.success);

            // update old post with new body
            post.body = result.body;

            // bring back the post's content :)
            const updatedDiv = document.createElement('div');
            updatedDiv.className = 'post-body';
            updatedDiv.textContent = result.body;
            textarea.replaceWith(updatedDiv);

            // reset the edit button 
            editButton.textContent = 'Edit';
            editButton.onclick = function() {
                enable_post_edit(post, updatedDiv, editButton)
            }
            editButton.disabled = false;
        })
        .catch(error => {
            console.log('Error:', error);

            // reset despite error
            editButton.disabled = false;
            editButton.textContent = 'Edit';
        });
    }
}

function handle_likes(post_id, likeCount, postLikesDiv) {
    if (!CURRENT_USER) {
        window.location.href = '/login';
        return;
    }
    
    fetch(`/like_unlike/${post_id}`, {
        method: 'PUT'
    })
    .then(response => response.json())
    .then(result => {
        console.log(result.action)

        // update like count
        let currentLikes = parseInt(likeCount.textContent)
        if (result.action === "liked") {
            likeCount.textContent = currentLikes + 1;
        }
        else if (result.action === "unliked") {
            likeCount.textContent = currentLikes - 1;
        }

        // update visual 
        check_liked(post_id, postLikesDiv)
    })
    .catch(error => console.log("Error:", error));
}

function check_liked(post_id, postLikesDiv) {
    fetch(`/like_unlike/${post_id}`)
    .then(response => response.json())
    .then(result => {
        console.log(result.inliked)

        if (result.inliked === 'yes') {
            postLikesDiv.classList.add('liked-post');
        }
        else if (result.inliked === 'no') {
            postLikesDiv.classList.remove('liked-post');
        }
    })
    .catch(error => {
        console.log('Error:', error);
    })
}

function render_comments(post_id, commentsContainer) {
    fetch(`/get_comments/${post_id}`)
    .then(response => response.json())
    .then(result => {
        console.log(`First returned comment: ${result.comments[0]}`)

        result.comments.forEach(comment => {
            const commentClone = document.querySelector('#comment-template').content.cloneNode(true);
            
            const commentUserLink = commentClone.querySelector('.comment-user-link');
            commentUserLink.textContent = comment.user;
            commentUserLink.href = `/users/${comment.user}`;

            commentClone.querySelector('.comment-body').textContent = comment.body;
            commentClone.querySelector('.comment-timestamp').textContent = new Date(comment.timestamp).toLocaleString();

            commentsContainer.append(commentClone);
        })
    })
    .catch(error => {
        console.log('Error:', error);

        redirect_not_found();
    })
}

function redirect_not_found() {
    window.location.href = '/page_not_found';
    return;
}